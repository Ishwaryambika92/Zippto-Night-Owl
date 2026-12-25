-- ============================================================================
-- Zippto Night Owl — Phase 4: MySQL 8.0 Relational Schema
-- ============================================================================
-- Target Database : zippto_night_owl
-- Engine          : InnoDB (ACID transactions + foreign key enforcement)
-- Design Rules    :
--   - Non-destructive (`CREATE TABLE IF NOT EXISTS`, never DROP TABLE).
--   - Preserves cleaned schemas, original 24-hour rider costs, and raw
--     business_costs parameters without pre-computing contribution margin.
--   - Enforces primary keys, foreign keys, CHECK constraints, and indexes.
-- ============================================================================

USE zippto_night_owl;

-- ----------------------------------------------------------------------------
-- 1. DIMENSION & COST TABLES (Load First)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(16) NOT NULL,
    city        VARCHAR(20) NOT NULL,
    signup_date DATE        NOT NULL,
    CONSTRAINT pk_customers PRIMARY KEY (customer_id),
    CONSTRAINT chk_customers_city CHECK (city IN ('Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai')),
    INDEX idx_customers_city (city),
    INDEX idx_customers_signup_date (signup_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS stores (
    store_id      VARCHAR(12) NOT NULL,
    city          VARCHAR(20) NOT NULL,
    night_enabled TINYINT(1)  NOT NULL,
    CONSTRAINT pk_stores PRIMARY KEY (store_id),
    CONSTRAINT chk_stores_city CHECK (city IN ('Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai')),
    CONSTRAINT chk_stores_night_enabled CHECK (night_enabled IN (0, 1)),
    INDEX idx_stores_city_night (city, night_enabled)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS riders (
    rider_id VARCHAR(12) NOT NULL,
    city     VARCHAR(20) NOT NULL,
    CONSTRAINT pk_riders PRIMARY KEY (rider_id),
    CONSTRAINT chk_riders_city CHECK (city IN ('Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai')),
    INDEX idx_riders_city (city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS experiment_assignment (
    customer_id      VARCHAR(16) NOT NULL,
    experiment_group VARCHAR(20) NOT NULL,
    assigned_at      DATE        NOT NULL,
    CONSTRAINT pk_experiment_assignment PRIMARY KEY (customer_id),
    CONSTRAINT fk_exp_customer FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT chk_exp_group CHECK (experiment_group IN ('control', 'free_delivery')),
    INDEX idx_exp_group (experiment_group)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS rider_hourly_cost (
    hour                 TINYINT UNSIGNED NOT NULL,
    rider_cost_per_order DECIMAL(10, 2)   NOT NULL,
    CONSTRAINT pk_rider_hourly_cost PRIMARY KEY (hour),
    CONSTRAINT chk_rider_hour_range CHECK (hour BETWEEN 0 AND 23),
    CONSTRAINT chk_rider_cost_nonneg CHECK (rider_cost_per_order >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS business_costs (
    id                                       TINYINT UNSIGNED NOT NULL,
    gross_margin_on_goods                    DECIMAL(5, 4)    NOT NULL,
    packaging_cost_per_order                 DECIMAL(10, 2)   NOT NULL,
    night_store_cost_per_store_per_night_inr DECIMAL(10, 2)   NOT NULL,
    notes                                    TEXT             NOT NULL,
    CONSTRAINT pk_business_costs PRIMARY KEY (id),
    CONSTRAINT chk_bc_margin CHECK (gross_margin_on_goods >= 0 AND gross_margin_on_goods <= 1),
    CONSTRAINT chk_bc_packaging CHECK (packaging_cost_per_order >= 0),
    CONSTRAINT chk_bc_night_store CHECK (night_store_cost_per_store_per_night_inr >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- ----------------------------------------------------------------------------
-- 2. MASTER PRODUCTION FACT TABLE (Load Second — from orders_cleaned_all.csv)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS orders (
    order_id               VARCHAR(16)      NOT NULL,
    customer_id            VARCHAR(16)      NOT NULL,
    store_id               VARCHAR(12)      NOT NULL,
    rider_id               VARCHAR(12)      NOT NULL,
    city                   VARCHAR(20)      NOT NULL,
    source_system          VARCHAR(16)      NOT NULL,
    status                 VARCHAR(16)      NOT NULL,
    gmv                    DECIMAL(10, 2)   NOT NULL,
    discount               DECIMAL(10, 2)   NOT NULL,
    delivery_fee           DECIMAL(10, 2)   NOT NULL,
    promo_code             VARCHAR(16)      NULL,
    promised_minutes       TINYINT UNSIGNED NOT NULL,
    delivered_minutes      TINYINT UNSIGNED NULL,
    is_test                TINYINT(1)       NOT NULL,
    source_row_index       INT UNSIGNED     NOT NULL,
    city_raw               VARCHAR(20)      NOT NULL,
    created_at_raw         VARCHAR(25)      NOT NULL,
    is_utc_raw             TINYINT(1)       NOT NULL,
    created_at_ist         DATETIME         NOT NULL,
    order_date_ist         DATE             NOT NULL,
    order_hour_ist         TINYINT UNSIGNED NOT NULL,
    is_night               TINYINT(1)       NOT NULL,
    is_since_launch        TINYINT(1)       NOT NULL,
    duplicate_sources_seen VARCHAR(24)      NOT NULL,
    had_duplicate_in_raw   TINYINT(1)       NOT NULL,
    has_promo              TINYINT(1)       NOT NULL,
    parent_order_id        VARCHAR(16)      NULL,
    parent_created_at_ist  DATETIME         NULL,
    parent_is_night        TINYINT(1)       NULL,
    parent_is_since_launch TINYINT(1)       NULL,
    CONSTRAINT pk_orders PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT fk_orders_store FOREIGN KEY (store_id) REFERENCES stores (store_id),
    CONSTRAINT fk_orders_rider FOREIGN KEY (rider_id) REFERENCES riders (rider_id),
    CONSTRAINT fk_orders_hour FOREIGN KEY (order_hour_ist) REFERENCES rider_hourly_cost (hour),
    CONSTRAINT fk_orders_parent FOREIGN KEY (parent_order_id) REFERENCES orders (order_id),
    CONSTRAINT chk_orders_city CHECK (city IN ('Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai')),
    CONSTRAINT chk_orders_source CHECK (source_system IN ('app', 'legacy_pos')),
    CONSTRAINT chk_orders_status CHECK (status IN ('DELIVERED', 'REFUNDED', 'CANCELLED')),
    CONSTRAINT chk_orders_prod_only CHECK (is_test = 0),
    CONSTRAINT chk_orders_fees_nonneg CHECK (discount >= 0 AND delivery_fee >= 0),
    INDEX idx_orders_status_launch_night (status, is_since_launch, is_night),
    INDEX idx_orders_city_launch (city, is_since_launch),
    INDEX idx_orders_customer (customer_id),
    INDEX idx_orders_store_date (store_id, order_date_ist),
    INDEX idx_orders_rider (rider_id),
    INDEX idx_orders_created_ist (created_at_ist),
    INDEX idx_orders_parent (parent_order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- ----------------------------------------------------------------------------
-- 3. STATUS-PARTITIONED FACT TABLES (Load Third)
--    Note: These mirror the cleaned status tables (`orders_delivered.csv`,
--    `orders_refunded.csv`, `orders_cancelled.csv`) with 1-to-1 FK references
--    back to `orders` so analytical queries can target the exact business view
--    without mixing cancelled or unlinked refund rows.
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS delivered_orders (
    order_id               VARCHAR(16)      NOT NULL,
    customer_id            VARCHAR(16)      NOT NULL,
    store_id               VARCHAR(12)      NOT NULL,
    rider_id               VARCHAR(12)      NOT NULL,
    city                   VARCHAR(20)      NOT NULL,
    source_system          VARCHAR(16)      NOT NULL,
    status                 VARCHAR(16)      NOT NULL,
    gmv                    DECIMAL(10, 2)   NOT NULL,
    discount               DECIMAL(10, 2)   NOT NULL,
    delivery_fee           DECIMAL(10, 2)   NOT NULL,
    promo_code             VARCHAR(16)      NULL,
    promised_minutes       TINYINT UNSIGNED NOT NULL,
    delivered_minutes      TINYINT UNSIGNED NOT NULL,
    is_test                TINYINT(1)       NOT NULL,
    source_row_index       INT UNSIGNED     NOT NULL,
    city_raw               VARCHAR(20)      NOT NULL,
    created_at_raw         VARCHAR(25)      NOT NULL,
    is_utc_raw             TINYINT(1)       NOT NULL,
    created_at_ist         DATETIME         NOT NULL,
    order_date_ist         DATE             NOT NULL,
    order_hour_ist         TINYINT UNSIGNED NOT NULL,
    is_night               TINYINT(1)       NOT NULL,
    is_since_launch        TINYINT(1)       NOT NULL,
    duplicate_sources_seen VARCHAR(24)      NOT NULL,
    had_duplicate_in_raw   TINYINT(1)       NOT NULL,
    has_promo              TINYINT(1)       NOT NULL,
    is_on_time             TINYINT(1)       NOT NULL,
    refund_order_id        VARCHAR(16)      NULL,
    refund_created_at_ist  DATETIME         NULL,
    refund_gmv             DECIMAL(10, 2)   NOT NULL,
    refund_abs_gmv         DECIMAL(10, 2)   NOT NULL,
    is_refunded            TINYINT(1)       NOT NULL,
    is_full_refund         TINYINT(1)       NOT NULL,
    net_gmv                DECIMAL(10, 2)   NOT NULL,
    CONSTRAINT pk_delivered_orders PRIMARY KEY (order_id),
    CONSTRAINT fk_deliv_order FOREIGN KEY (order_id) REFERENCES orders (order_id),
    CONSTRAINT fk_deliv_customer FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT fk_deliv_store FOREIGN KEY (store_id) REFERENCES stores (store_id),
    CONSTRAINT fk_deliv_rider FOREIGN KEY (rider_id) REFERENCES riders (rider_id),
    CONSTRAINT fk_deliv_hour FOREIGN KEY (order_hour_ist) REFERENCES rider_hourly_cost (hour),
    CONSTRAINT fk_deliv_refund_order FOREIGN KEY (refund_order_id) REFERENCES orders (order_id),
    CONSTRAINT chk_deliv_status CHECK (status = 'DELIVERED'),
    CONSTRAINT chk_deliv_prod_only CHECK (is_test = 0),
    CONSTRAINT chk_deliv_gmv_pos CHECK (gmv > 0 AND net_gmv >= 0),
    INDEX idx_deliv_launch_night_city (is_since_launch, is_night, city),
    INDEX idx_deliv_store_night_date (store_id, is_since_launch, is_night, order_date_ist),
    INDEX idx_deliv_customer_launch_night (customer_id, is_since_launch, is_night),
    INDEX idx_deliv_created_ist (created_at_ist),
    INDEX idx_deliv_is_refunded (is_refunded),
    INDEX idx_deliv_hour (order_hour_ist),
    INDEX idx_deliv_rider (rider_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS refunds (
    order_id               VARCHAR(16)      NOT NULL,
    customer_id            VARCHAR(16)      NOT NULL,
    store_id               VARCHAR(12)      NOT NULL,
    rider_id               VARCHAR(12)      NOT NULL,
    city                   VARCHAR(20)      NOT NULL,
    source_system          VARCHAR(16)      NOT NULL,
    status                 VARCHAR(16)      NOT NULL,
    gmv                    DECIMAL(10, 2)   NOT NULL,
    discount               DECIMAL(10, 2)   NOT NULL,
    delivery_fee           DECIMAL(10, 2)   NOT NULL,
    promo_code             VARCHAR(16)      NULL,
    promised_minutes       TINYINT UNSIGNED NOT NULL,
    delivered_minutes      TINYINT UNSIGNED NULL,
    is_test                TINYINT(1)       NOT NULL,
    source_row_index       INT UNSIGNED     NOT NULL,
    city_raw               VARCHAR(20)      NOT NULL,
    created_at_raw         VARCHAR(25)      NOT NULL,
    is_utc_raw             TINYINT(1)       NOT NULL,
    created_at_ist         DATETIME         NOT NULL,
    order_date_ist         DATE             NOT NULL,
    order_hour_ist         TINYINT UNSIGNED NOT NULL,
    is_night               TINYINT(1)       NOT NULL,
    is_since_launch        TINYINT(1)       NOT NULL,
    duplicate_sources_seen VARCHAR(24)      NOT NULL,
    had_duplicate_in_raw   TINYINT(1)       NOT NULL,
    has_promo              TINYINT(1)       NOT NULL,
    parent_order_id        VARCHAR(16)      NOT NULL,
    parent_created_at_ist  DATETIME         NOT NULL,
    parent_order_date_ist  DATE             NOT NULL,
    parent_order_hour_ist  TINYINT UNSIGNED NOT NULL,
    parent_is_night        TINYINT(1)       NOT NULL,
    parent_is_since_launch TINYINT(1)       NOT NULL,
    parent_gmv             DECIMAL(10, 2)   NOT NULL,
    parent_discount        DECIMAL(10, 2)   NOT NULL,
    parent_delivery_fee    DECIMAL(10, 2)   NOT NULL,
    refund_abs_gmv         DECIMAL(10, 2)   NOT NULL,
    refund_lag_hours       DECIMAL(6, 2)    NOT NULL,
    CONSTRAINT pk_refunds PRIMARY KEY (order_id),
    CONSTRAINT uq_refunds_parent_order_id UNIQUE (parent_order_id),
    CONSTRAINT fk_refunds_order FOREIGN KEY (order_id) REFERENCES orders (order_id),
    CONSTRAINT fk_refunds_parent_delivered FOREIGN KEY (parent_order_id) REFERENCES delivered_orders (order_id),
    CONSTRAINT fk_refunds_customer FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT fk_refunds_store FOREIGN KEY (store_id) REFERENCES stores (store_id),
    CONSTRAINT fk_refunds_rider FOREIGN KEY (rider_id) REFERENCES riders (rider_id),
    CONSTRAINT fk_refunds_hour FOREIGN KEY (order_hour_ist) REFERENCES rider_hourly_cost (hour),
    CONSTRAINT fk_refunds_parent_hour FOREIGN KEY (parent_order_hour_ist) REFERENCES rider_hourly_cost (hour),
    CONSTRAINT chk_refunds_status CHECK (status = 'REFUNDED'),
    CONSTRAINT chk_refunds_prod_only CHECK (is_test = 0),
    CONSTRAINT chk_refunds_neg_gmv CHECK (gmv < 0 AND refund_abs_gmv > 0),
    INDEX idx_refunds_parent_launch_night (parent_is_since_launch, parent_is_night, city),
    INDEX idx_refunds_customer (customer_id),
    INDEX idx_refunds_store_date (store_id, parent_order_date_ist)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE IF NOT EXISTS cancelled_orders (
    order_id               VARCHAR(16)      NOT NULL,
    customer_id            VARCHAR(16)      NOT NULL,
    store_id               VARCHAR(12)      NOT NULL,
    rider_id               VARCHAR(12)      NOT NULL,
    city                   VARCHAR(20)      NOT NULL,
    source_system          VARCHAR(16)      NOT NULL,
    status                 VARCHAR(16)      NOT NULL,
    gmv                    DECIMAL(10, 2)   NOT NULL,
    discount               DECIMAL(10, 2)   NOT NULL,
    delivery_fee           DECIMAL(10, 2)   NOT NULL,
    promo_code             VARCHAR(16)      NULL,
    promised_minutes       TINYINT UNSIGNED NOT NULL,
    delivered_minutes      TINYINT UNSIGNED NULL,
    is_test                TINYINT(1)       NOT NULL,
    source_row_index       INT UNSIGNED     NOT NULL,
    city_raw               VARCHAR(20)      NOT NULL,
    created_at_raw         VARCHAR(25)      NOT NULL,
    is_utc_raw             TINYINT(1)       NOT NULL,
    created_at_ist         DATETIME         NOT NULL,
    order_date_ist         DATE             NOT NULL,
    order_hour_ist         TINYINT UNSIGNED NOT NULL,
    is_night               TINYINT(1)       NOT NULL,
    is_since_launch        TINYINT(1)       NOT NULL,
    duplicate_sources_seen VARCHAR(24)      NOT NULL,
    had_duplicate_in_raw   TINYINT(1)       NOT NULL,
    has_promo              TINYINT(1)       NOT NULL,
    CONSTRAINT pk_cancelled_orders PRIMARY KEY (order_id),
    CONSTRAINT fk_cancelled_order FOREIGN KEY (order_id) REFERENCES orders (order_id),
    CONSTRAINT fk_cancelled_customer FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT fk_cancelled_store FOREIGN KEY (store_id) REFERENCES stores (store_id),
    CONSTRAINT fk_cancelled_rider FOREIGN KEY (rider_id) REFERENCES riders (rider_id),
    CONSTRAINT fk_cancelled_hour FOREIGN KEY (order_hour_ist) REFERENCES rider_hourly_cost (hour),
    CONSTRAINT chk_cancelled_status CHECK (status = 'CANCELLED'),
    CONSTRAINT chk_cancelled_prod_only CHECK (is_test = 0),
    INDEX idx_cancelled_launch_night_city (is_since_launch, is_night, city),
    INDEX idx_cancelled_customer (customer_id),
    INDEX idx_cancelled_store_date (store_id, order_date_ist)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
