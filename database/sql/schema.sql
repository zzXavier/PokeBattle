-- 宝可梦数据库 完整表结构
-- 主表 + 抗性弱实体 + 用户自创表
DROP TABLE IF EXISTS saved_evaluations;
DROP TABLE IF EXISTS pokemon_resistance;
DROP TABLE IF EXISTS official_pokemon;

-- 1. 官方宝可梦主表
CREATE TABLE official_pokemon (
    pokedex_number INT PRIMARY KEY COMMENT '图鉴编号(PK)',
    name VARCHAR(50) NOT NULL COMMENT '名称',
    japanese_name VARCHAR(50) COMMENT '日文名',
    type1 VARCHAR(20) NOT NULL COMMENT '主属性',
    type2 VARCHAR(20) COMMENT '副属性',
    hp INT NOT NULL COMMENT '血量',
    attack INT NOT NULL COMMENT '攻击',
    defense INT NOT NULL COMMENT '防御',
    sp_attack INT NOT NULL COMMENT '特攻',
    sp_defense INT NOT NULL COMMENT '特防',
    speed INT NOT NULL COMMENT '速度',
    base_total INT NOT NULL COMMENT '能力总和',
    abilities TEXT COMMENT '特性',
    height_m DECIMAL(4,2) COMMENT '身高',
    weight_kg DECIMAL(6,2) COMMENT '体重',
    capture_rate INT COMMENT '捕获率',
    base_egg_steps INT COMMENT '孵化步数',
    percentage_male DECIMAL(5,2) COMMENT '雄性比例',
    generation INT NOT NULL COMMENT '世代',
    is_legendary TINYINT DEFAULT 0 COMMENT '是否传说'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. 宝可梦抗性表（弱实体）
CREATE TABLE pokemon_resistance (
    resistance_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '抗性ID(PK)',
    pokedex_number INT NOT NULL COMMENT '关联图鉴编号(FK)',
    against_bug DECIMAL(3,1) DEFAULT 1.0,
    against_dark DECIMAL(3,1) DEFAULT 1.0,
    against_dragon DECIMAL(3,1) DEFAULT 1.0,
    against_electric DECIMAL(3,1) DEFAULT 1.0,
    against_fairy DECIMAL(3,1) DEFAULT 1.0,
    against_fighting DECIMAL(3,1) DEFAULT 1.0,
    against_fire DECIMAL(3,1) DEFAULT 1.0,
    against_flying DECIMAL(3,1) DEFAULT 1.0,
    against_ghost DECIMAL(3,1) DEFAULT 1.0,
    against_grass DECIMAL(3,1) DEFAULT 1.0,
    against_ground DECIMAL(3,1) DEFAULT 1.0,
    against_ice DECIMAL(3,1) DEFAULT 1.0,
    against_normal DECIMAL(3,1) DEFAULT 1.0,
    against_poison DECIMAL(3,1) DEFAULT 1.0,
    against_psychic DECIMAL(3,1) DEFAULT 1.0,
    against_rock DECIMAL(3,1) DEFAULT 1.0,
    against_steel DECIMAL(3,1) DEFAULT 1.0,
    against_water DECIMAL(3,1) DEFAULT 1.0,
    UNIQUE (pokedex_number),
    FOREIGN KEY (pokedex_number) REFERENCES official_pokemon(pokedex_number)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 用户自创宝可梦表
CREATE TABLE saved_evaluations (
    eval_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '记录ID(PK)',
    pokedex_number INT COMMENT '关联官方宝可梦(FK)',
    custom_name VARCHAR(50) NOT NULL COMMENT '自定义名称',
    type1 VARCHAR(20) NOT NULL COMMENT '主属性',
    type2 VARCHAR(20) COMMENT '副属性',
    hp INT NOT NULL,
    attack INT NOT NULL,
    defense INT NOT NULL,
    sp_attack INT NOT NULL,
    sp_defense INT NOT NULL,
    speed INT NOT NULL,
    base_total INT NOT NULL,
    rank VARCHAR(30) COMMENT '评级',
    battle_role VARCHAR(30) COMMENT '战斗定位',
    create_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (pokedex_number) REFERENCES official_pokemon(pokedex_number)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;