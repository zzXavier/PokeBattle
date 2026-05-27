#!/usr/bin/env python3
"""
宝可梦信息爬虫脚本
==================
数据来源: PokéAPI (https://pokeapi.co)
功能: 爬取所有宝可梦的名称、属性、能力、基础数值、描述文本和官方图片
输出: 
  - pokemon_data/ 目录下按编号保存每只宝可梦的图片
  - pokemon_all.json 包含所有宝可梦的完整信息
  - pokemon_summary.csv 包含精简的汇总表格

使用方法:
  pip install requests aiohttp aiofiles
  python pokemon_scraper.py

可选参数:
  --limit N       只爬取前 N 只宝可梦（默认: 全部）
  --workers N     并发数（默认: 20）
  --no-images     不下载图片
  --output DIR    输出目录（默认: pokemon_data）
"""

import argparse
import asyncio
import json
import os
import sys
import time
import csv
from dataclasses import dataclass, field, asdict
from typing import Optional

try:
    import aiohttp
    import aiofiles
except ImportError:
    print("=" * 60)
    print("请先安装依赖库:")
    print("  pip install aiohttp aiofiles")
    print("=" * 60)
    sys.exit(1)


# ─────────────────────────── 数据模型 ───────────────────────────

@dataclass
class PokemonInfo:
    """单只宝可梦的完整信息"""
    id: int                                  # 全国图鉴编号
    name: str                                # 英文名
    name_ja: str = ""                        # 日文名
    name_zh: str = ""                        # 中文名（如有）
    genus: str = ""                          # 分类（如: 种子宝可梦）
    types: list = field(default_factory=list)        # 属性 [草, 毒]
    abilities: list = field(default_factory=list)    # 特性
    hidden_ability: str = ""                         # 隐藏特性
    height: float = 0.0                      # 身高(米)
    weight: float = 0.0                      # 体重(千克)
    base_stats: dict = field(default_factory=dict)   # 基础数值
    base_experience: int = 0                 # 基础经验值
    flavor_text: str = ""                    # 描述文本(英文)
    flavor_text_ja: str = ""                 # 描述文本(日文)
    generation: str = ""                     # 世代
    color: str = ""                          # 颜色
    shape: str = ""                          # 体型
    habitat: str = ""                        # 栖息地
    is_legendary: bool = False               # 是否为传说中的宝可梦
    is_mythical: bool = False                # 是否为幻之宝可梦
    evolution_chain_url: str = ""            # 进化链URL
    image_url: str = ""                      # 官方插画URL
    sprite_url: str = ""                     # 像素图URL
    image_path: str = ""                     # 本地图片路径


# ─────────────────────────── API 配置 ───────────────────────────

BASE_URL = "https://pokeapi.co/api/v2"
OFFICIAL_ARTWORK_URL = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
    "sprites/pokemon/other/official-artwork/{id}.png"
)
SPRITE_URL = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
    "sprites/pokemon/{id}.png"
)


# ─────────────────────────── 核心爬虫 ───────────────────────────

class PokemonScraper:
    def __init__(self, output_dir: str = "pokemon_data", 
                 max_workers: int = 20, download_images: bool = True):
        self.output_dir = output_dir
        self.image_dir = os.path.join(output_dir, "images")
        self.sprite_dir = os.path.join(output_dir, "sprites")
        self.max_workers = max_workers
        self.download_images = download_images
        self.results: list[PokemonInfo] = []
        self.errors: list[str] = []
        self.semaphore: Optional[asyncio.Semaphore] = None

        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        if download_images:
            os.makedirs(self.image_dir, exist_ok=True)
            os.makedirs(self.sprite_dir, exist_ok=True)

    async def fetch_json(self, session: aiohttp.ClientSession, url: str) -> dict:
        """带重试的 JSON 请求"""
        for attempt in range(3):
            try:
                async with self.semaphore:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        if resp.status == 200:
                            return await resp.json()
                        elif resp.status == 404:
                            return {}
                        else:
                            await asyncio.sleep(1 * (attempt + 1))
            except (aiohttp.ClientError, asyncio.TimeoutError):
                await asyncio.sleep(2 * (attempt + 1))
        return {}

    async def download_image(self, session: aiohttp.ClientSession, 
                              url: str, filepath: str) -> bool:
        """下载图片到本地"""
        if not url or os.path.exists(filepath):
            return True
        for attempt in range(3):
            try:
                async with self.semaphore:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=60)) as resp:
                        if resp.status == 200:
                            data = await resp.read()
                            async with aiofiles.open(filepath, "wb") as f:
                                await f.write(data)
                            return True
            except (aiohttp.ClientError, asyncio.TimeoutError):
                await asyncio.sleep(2 * (attempt + 1))
        return False

    async def fetch_pokemon(self, session: aiohttp.ClientSession, pokemon_id: int) -> Optional[PokemonInfo]:
        """爬取单只宝可梦的完整信息"""
        # 1) 基础数据 (pokemon endpoint)
        data = await self.fetch_json(session, f"{BASE_URL}/pokemon/{pokemon_id}")
        if not data:
            self.errors.append(f"#{pokemon_id}: 基础数据获取失败")
            return None

        info = PokemonInfo(
            id=data["id"],
            name=data["name"].capitalize(),
            height=data["height"] / 10,          # 分米 → 米
            weight=data["weight"] / 10,           # 百克 → 千克
            base_experience=data.get("base_experience", 0) or 0,
            types=[t["type"]["name"].capitalize() for t in data["types"]],
            abilities=[
                a["ability"]["name"].replace("-", " ").title()
                for a in data["abilities"] if not a["is_hidden"]
            ],
            hidden_ability=next(
                (a["ability"]["name"].replace("-", " ").title()
                 for a in data["abilities"] if a["is_hidden"]),
                ""
            ),
            base_stats={
                stat["stat"]["name"].replace("-", " ").title(): stat["base_stat"]
                for stat in data["stats"]
            },
        )

        # 图片 URL
        info.image_url = OFFICIAL_ARTWORK_URL.format(id=pokemon_id)
        info.sprite_url = SPRITE_URL.format(id=pokemon_id)

        # 2) 物种数据 (pokemon-species endpoint) — 获取描述、日文名等
        species = await self.fetch_json(session, f"{BASE_URL}/pokemon-species/{pokemon_id}")
        if species:
            # 各语言名称
            for name_entry in species.get("names", []):
                lang = name_entry["language"]["name"].lower()
                if lang == "ja-hrkt":
                    info.name_ja = name_entry["name"]
                elif lang == "zh-hans":
                    info.name_zh = name_entry["name"]
                elif lang == "zh-hant" and not info.name_zh:
                    info.name_zh = name_entry["name"]

            # 分类 (genus)
            for g in species.get("genera", []):
                if g["language"]["name"] == "en":
                    info.genus = g["genus"]
                    break

            # 描述文本
            for ft in species.get("flavor_text_entries", []):
                if ft["language"]["name"] == "en" and not info.flavor_text:
                    info.flavor_text = ft["flavor_text"].replace("\n", " ").replace("\f", " ").strip()
                elif ft["language"]["name"] == "ja" and not info.flavor_text_ja:
                    info.flavor_text_ja = ft["flavor_text"].replace("\n", " ").replace("\f", " ").strip()

            # 其他元信息
            info.color = (species.get("color") or {}).get("name", "")
            info.shape = (species.get("shape") or {}).get("name", "")
            info.habitat = (species.get("habitat") or {}).get("name", "")
            info.is_legendary = species.get("is_legendary", False)
            info.is_mythical = species.get("is_mythical", False)
            info.generation = (species.get("generation") or {}).get("name", "").replace("generation-", "Gen ").upper()
            info.evolution_chain_url = (species.get("evolution_chain") or {}).get("url", "")

        # 3) 下载图片
        if self.download_images:
            img_path = os.path.join(self.image_dir, f"{pokemon_id:04d}_{data['name']}.png")
            spr_path = os.path.join(self.sprite_dir, f"{pokemon_id:04d}_{data['name']}.png")

            ok_img = await self.download_image(session, info.image_url, img_path)
            ok_spr = await self.download_image(session, info.sprite_url, spr_path)

            if ok_img:
                info.image_path = img_path
            if not ok_img:
                self.errors.append(f"#{pokemon_id} {info.name}: 官方插画下载失败")

        return info

    async def get_total_count(self, session: aiohttp.ClientSession) -> int:
        """获取宝可梦总数"""
        data = await self.fetch_json(session, f"{BASE_URL}/pokemon?limit=1")
        return data.get("count", 0)

    async def run(self, limit: Optional[int] = None):
        """主入口"""
        self.semaphore = asyncio.Semaphore(self.max_workers)

        conn = aiohttp.TCPConnector(limit=self.max_workers, force_close=False)
        async with aiohttp.ClientSession(connector=conn) as session:

            # 获取总数
            total = await self.get_total_count(session)
            if limit:
                total = min(total, limit)

            print(f"{'=' * 60}")
            print(f"  宝可梦爬虫启动")
            print(f"  总计: {total} 只 | 并发: {self.max_workers} | 图片: {'是' if self.download_images else '否'}")
            print(f"  输出: {os.path.abspath(self.output_dir)}")
            print(f"{'=' * 60}\n")

            start_time = time.time()
            completed = 0

            # 分批处理, 每批 50 只
            batch_size = 50
            for batch_start in range(1, total + 1, batch_size):
                batch_end = min(batch_start + batch_size, total + 1)
                ids = list(range(batch_start, batch_end))

                tasks = [self.fetch_pokemon(session, pid) for pid in ids]
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)

                for result in batch_results:
                    if isinstance(result, PokemonInfo):
                        self.results.append(result)
                    elif isinstance(result, Exception):
                        self.errors.append(str(result))

                completed += len(ids)
                elapsed = time.time() - start_time
                speed = completed / elapsed if elapsed > 0 else 0
                pct = completed / total * 100

                print(f"  进度: {completed}/{total} ({pct:.1f}%) | "
                      f"速度: {speed:.1f}只/秒 | "
                      f"已用时: {elapsed:.0f}s", end="\r")

            print(f"\n\n  ✅ 爬取完成! 成功: {len(self.results)} | 失败: {len(self.errors)}")
            print(f"  总耗时: {time.time() - start_time:.1f} 秒\n")

        # 排序
        self.results.sort(key=lambda p: p.id)

        # 保存结果
        self.save_json()
        self.save_csv()
        self.save_individual_json()

        if self.errors:
            print(f"\n  ⚠️  部分错误 ({len(self.errors)} 条):")
            for e in self.errors[:10]:
                print(f"    - {e}")
            if len(self.errors) > 10:
                print(f"    ... 及其他 {len(self.errors) - 10} 条")

    def save_json(self):
        """保存完整 JSON"""
        filepath = os.path.join(self.output_dir, "pokemon_all.json")
        data = []
        for p in self.results:
            d = asdict(p)
            data.append(d)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"  📄 已保存: {filepath} ({len(data)} 条)")

    def save_csv(self):
        """保存 CSV 摘要"""
        filepath = os.path.join(self.output_dir, "pokemon_summary.csv")
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "编号", "英文名", "日文名", "中文名", "分类",
                "属性1", "属性2", "特性", "隐藏特性",
                "身高(m)", "体重(kg)",
                "HP", "攻击", "防御", "特攻", "特防", "速度",
                "基础经验值", "世代", "传说", "幻兽",
                "描述", "图片URL"
            ])
            for p in self.results:
                stats = p.base_stats
                writer.writerow([
                    p.id, p.name, p.name_ja, p.name_zh, p.genus,
                    p.types[0] if len(p.types) > 0 else "",
                    p.types[1] if len(p.types) > 1 else "",
                    " / ".join(p.abilities), p.hidden_ability,
                    p.height, p.weight,
                    stats.get("Hp", ""), stats.get("Attack", ""),
                    stats.get("Defense", ""), stats.get("Special Attack", ""),
                    stats.get("Special Defense", ""), stats.get("Speed", ""),
                    p.base_experience, p.generation,
                    "是" if p.is_legendary else "否",
                    "是" if p.is_mythical else "否",
                    p.flavor_text[:200], p.image_url
                ])
        print(f"  📊 已保存: {filepath}")

    def save_individual_json(self):
        """为每只宝可梦保存单独的 JSON 文件"""
        detail_dir = os.path.join(self.output_dir, "details")
        os.makedirs(detail_dir, exist_ok=True)
        for p in self.results:
            fp = os.path.join(detail_dir, f"{p.id:04d}_{p.name.lower()}.json")
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(asdict(p), f, ensure_ascii=False, indent=2)
        print(f"  📁 已保存: {detail_dir}/ ({len(self.results)} 个文件)")


# ─────────────────────────── 入口 ───────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="宝可梦信息爬虫 — 基于 PokéAPI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python pokemon_scraper.py                    # 爬取全部宝可梦
  python pokemon_scraper.py --limit 151        # 只爬第一世代 (关都地区)
  python pokemon_scraper.py --limit 50 --no-images  # 前50只, 不下载图片
  python pokemon_scraper.py --workers 10       # 降低并发 (网络不好时)
        """
    )
    parser.add_argument("--limit", type=int, default=None,
                        help="只爬取前 N 只宝可梦 (默认: 全部)")
    parser.add_argument("--workers", type=int, default=20,
                        help="并发数 (默认: 20)")
    parser.add_argument("--no-images", action="store_true",
                        help="不下载图片")
    parser.add_argument("--output", type=str, default="pokemon_data",
                        help="输出目录 (默认: pokemon_data)")
    args = parser.parse_args()

    scraper = PokemonScraper(
        output_dir=args.output,
        max_workers=args.workers,
        download_images=not args.no_images,
    )
    asyncio.run(scraper.run(limit=args.limit))

    print(f"\n{'=' * 60}")
    print(f"  🎉 全部完成!")
    print(f"  输出目录: {os.path.abspath(args.output)}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
