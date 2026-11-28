SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS rka_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  slug VARCHAR(64) NOT NULL UNIQUE,
  label VARCHAR(128) NOT NULL,
  table_name VARCHAR(128) NOT NULL UNIQUE,
  position INT NOT NULL DEFAULT 0,
  enabled TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_design (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_design_category (category),
  INDEX idx_repositories_design_language (language),
  INDEX idx_repositories_design_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_coding (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_coding_category (category),
  INDEX idx_repositories_coding_language (language),
  INDEX idx_repositories_coding_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_ai (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_ai_category (category),
  INDEX idx_repositories_ai_language (language),
  INDEX idx_repositories_ai_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repositories_other (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  link VARCHAR(500) NOT NULL UNIQUE,
  installing JSON NULL,
  description TEXT NULL,
  tags JSON NULL,
  category VARCHAR(64) NOT NULL,
  language VARCHAR(128) NULL,
  stars INT NULL,
  license VARCHAR(64) NULL,
  missing_fields JSON NULL,
  training_version INT NULL,
  collected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_repositories_other_category (category),
  INDEX idx_repositories_other_language (language),
  INDEX idx_repositories_other_collected (collected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS repo_index (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  link VARCHAR(500) NOT NULL UNIQUE,
  category VARCHAR(64) NOT NULL,
  table_name VARCHAR(128) NOT NULL,
  table_id BIGINT NOT NULL,
  INDEX idx_repo_index_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS training_profile (
  id INT PRIMARY KEY,
  profile JSON NOT NULL,
  approved_version INT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS training_versions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  profile JSON NOT NULL,
  note VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  approved_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS agent_state (
  id INT PRIMARY KEY,
  state VARCHAR(20) NOT NULL DEFAULT 'untrained',
  paused TINYINT(1) NOT NULL DEFAULT 1,
  last_run DATETIME NULL,
  next_run DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS agent_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  run_id VARCHAR(64) NULL,
  repo_link VARCHAR(500) NULL,
  category VARCHAR(64) NULL,
  action ENUM('saved','skipped','failed') NOT NULL,
  reason TEXT NULL,
  timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_agent_logs_timestamp (timestamp),
  INDEX idx_agent_logs_category (category),
  INDEX idx_agent_logs_action (action)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO rka_categories (slug, label, table_name, position, enabled) VALUES
  ('design', 'Design', 'repositories_design', 1, 1),
  ('coding', 'Coding', 'repositories_coding', 2, 1),
  ('ai', 'AI', 'repositories_ai', 3, 1),
  ('other', 'Other', 'repositories_other', 4, 1);

