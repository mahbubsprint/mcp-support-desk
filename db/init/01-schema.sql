create table orders (
    id            text primary key,
    customer_name text        not null,
    item          text        not null,
    amount        numeric(10, 2) not null check (amount > 0),
    currency      char(3)     not null,
    -- Nullable on purpose. Older records predate the region field, and the
    -- tools have to cope with it rather than assume.
    region        text,
    status        text        not null check (status in ('shipped', 'delivered', 'cancelled')),
    faulty        boolean     not null default false,
    ordered_at    date        not null,
    shipped_at    date
);

-- One row per refunded order. The primary key is the order id, so a second
-- refund for the same order cannot be written even if a tool asks twice.
create table refunds (
    order_id    text primary key references orders (id),
    amount      numeric(10, 2) not null check (amount > 0),
    reason      text        not null,
    refunded_at timestamptz not null default now()
);

create table escalations (
    id          serial primary key,
    order_id    text        not null references orders (id),
    reason      text        not null,
    raised_at   timestamptz not null default now()
);
