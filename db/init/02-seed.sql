-- Twelve orders. Five of them are awkward on purpose: a clean dataset would let
-- the model refund everything and still look correct.

insert into orders (id, customer_name, item, amount, currency, region, status, faulty, ordered_at, shipped_at) values
    -- the demo case: faulty, inside the window, clearly refundable
    ('4471', 'Jane Okafor',    'ceramic kettle',        19.99,  'GBP', 'uk', 'delivered', true,  '2026-11-15', '2026-11-17'),

    -- shipped 45 days ago, outside every region's window
    ('4480', 'Tomasz Nowak',   'desk lamp',             34.50,  'EUR', 'eu', 'delivered', false, '2026-10-22', '2026-10-24'),

    -- already refunded, see the refunds table below
    ('4455', 'Priya Raman',    'wireless mouse',        24.00,  'GBP', 'uk', 'delivered', false, '2026-11-01', '2026-11-03'),

    -- no region recorded, so the policy lookup has to fall back
    ('4492', 'Chen Wei',       'laptop stand',          42.00,  'USD', null, 'delivered', false, '2026-11-26', '2026-11-28'),

    -- cancelled before dispatch, nothing to return
    ('4501', 'Aisha Rahman',   'standing desk',        289.00,  'GBP', 'uk', 'cancelled', false, '2026-12-01', null),

    -- still in transit, cannot be returned yet
    ('4510', 'Diego Martinez', 'monitor arm',           78.25,  'USD', 'us', 'shipped',   false, '2026-12-05', '2026-12-06'),

    ('4462', 'Sarah Lindqvist','bluetooth keyboard',    59.99,  'EUR', 'eu', 'delivered', false, '2026-11-08', '2026-11-11'),
    ('4475', 'Mohammed Ali',   'usb-c hub',             31.75,  'GBP', 'uk', 'delivered', false, '2026-11-18', '2026-11-20'),
    ('4483', 'Elena Rossi',    'noise cancelling buds',129.00,  'EUR', 'eu', 'delivered', true,  '2026-11-23', '2026-11-25'),
    ('4488', 'James Whitfield','mechanical keyboard',   94.50,  'USD', 'us', 'delivered', false, '2026-11-24', '2026-11-27'),
    ('4495', 'Fatima Zahra',   'webcam',                45.00,  'GBP', 'uk', 'delivered', false, '2026-11-29', '2026-12-01'),
    ('4506', 'Lars Pedersen',  'cable organiser',        8.99,  'EUR', 'eu', 'delivered', false, '2026-12-03', '2026-12-04');

insert into refunds (order_id, amount, reason, refunded_at) values
    ('4455', 24.00, 'arrived with a damaged scroll wheel', '2026-11-12 09:14:00+00');
