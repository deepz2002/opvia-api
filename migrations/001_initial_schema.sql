-- TravelSmarter AI Advisor — Initial Schema
-- Run this in the Supabase SQL Editor

-- ──────────────────────────────────────────
-- 1. users
-- ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT        NOT NULL,
    email       TEXT        NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ──────────────────────────────────────────
-- 2. user_points
-- ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_points (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    points_balance  INTEGER     NOT NULL DEFAULT 0,
    currency        TEXT        NOT NULL DEFAULT 'INR',
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id)
);

-- ──────────────────────────────────────────
-- 3. redemption_options
-- ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS redemption_options (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    label            TEXT        NOT NULL,
    type             TEXT        NOT NULL CHECK (type IN ('flight', 'hotel', 'voucher', 'upgrade', 'other')),
    points_required  INTEGER     NOT NULL,
    cash_value       INTEGER     NOT NULL,      -- value in INR
    availability     TEXT        NOT NULL CHECK (availability IN ('available', 'limited', 'unavailable')),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ──────────────────────────────────────────
-- 4. Seed data
-- ──────────────────────────────────────────

-- Fixed user id used throughout the demo
INSERT INTO users (id, name, email)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    'Deepak Anand',
    'deepak@example.com'
)
ON CONFLICT (id) DO NOTHING;

-- Points balance
INSERT INTO user_points (user_id, points_balance, currency)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    42000,
    'INR'
)
ON CONFLICT (user_id) DO NOTHING;

-- Redemption options (deterministic UUIDs for reproducibility)
INSERT INTO redemption_options (id, label, type, points_required, cash_value, availability)
VALUES
    (
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        'Bengaluru → Dubai flight',
        'flight',
        35000,
        28000,
        'available'
    ),
    (
        'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
        'Dubai hotel stay',
        'hotel',
        40000,
        18000,
        'limited'
    ),
    (
        'cccccccc-cccc-cccc-cccc-cccccccccccc',
        'Airport lounge voucher',
        'voucher',
        8000,
        2000,
        'available'
    )
ON CONFLICT (id) DO NOTHING;
