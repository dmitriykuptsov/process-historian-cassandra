USE ph;

CREATE TABLE IF NOT EXISTS AnalyticsJobs (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    owner VARCHAR(100) NOT NULL,
    schedule_id INT NULL,
    analysis_type VARCHAR(32) NOT NULL,
    tags_json TEXT NOT NULL,
    parameters_json TEXT NOT NULL,
    start_at DATETIME NOT NULL,
    end_at DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'queued',
    results_json LONGTEXT NULL,
    error VARCHAR(1000) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at DATETIME NULL,
    finished_at DATETIME NULL,
    INDEX ix_AnalyticsJobs_owner (owner),
    INDEX ix_AnalyticsJobs_created_at (created_at),
    INDEX ix_AnalyticsJobs_schedule_id (schedule_id)
);

SET @schedule_id_column_ddl = IF(
    EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = 'AnalyticsJobs'
          AND COLUMN_NAME = 'schedule_id'
    ),
    'SELECT 1',
    'ALTER TABLE AnalyticsJobs ADD COLUMN schedule_id INT NULL'
);
PREPARE schedule_id_column_stmt FROM @schedule_id_column_ddl;
EXECUTE schedule_id_column_stmt;
DEALLOCATE PREPARE schedule_id_column_stmt;

SET @schedule_id_index_ddl = IF(
    EXISTS (
        SELECT 1 FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = 'AnalyticsJobs'
          AND INDEX_NAME = 'ix_AnalyticsJobs_schedule_id'
    ),
    'SELECT 1',
    'ALTER TABLE AnalyticsJobs ADD INDEX ix_AnalyticsJobs_schedule_id (schedule_id)'
);
PREPARE schedule_id_index_stmt FROM @schedule_id_index_ddl;
EXECUTE schedule_id_index_stmt;
DEALLOCATE PREPARE schedule_id_index_stmt;

CREATE TABLE IF NOT EXISTS AnalyticsSchedules (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    owner VARCHAR(100) NOT NULL,
    name VARCHAR(100) NOT NULL,
    analysis_type VARCHAR(32) NOT NULL,
    tags_json TEXT NOT NULL,
    parameters_json TEXT NOT NULL,
    lookback_minutes INT NOT NULL,
    interval_minutes INT NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    next_run_at DATETIME NOT NULL,
    last_run_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX ix_AnalyticsSchedules_owner (owner),
    INDEX ix_AnalyticsSchedules_due (enabled, next_run_at)
);
