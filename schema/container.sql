-- Apply to the owned cluster schema after bmdynip-schema-v1.sql.
-- Keep a new installation paused until the native writer has stopped.
CREATE TABLE IF NOT EXISTS RunnerState (
    id TINYINT UNSIGNED PRIMARY KEY CHECK (id = 1),
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    expression VARCHAR(255) NOT NULL DEFAULT '*/5 * * * *',
    lastMinute BIGINT NOT NULL DEFAULT 0,
    snapshot LONGTEXT NULL CHECK (snapshot IS NULL OR JSON_VALID(snapshot))
) ENGINE=InnoDB DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
INSERT INTO RunnerState (id) VALUES (1) ON DUPLICATE KEY UPDATE id=id;
