-- Sales transactions table
CREATE TABLE IF NOT EXISTS sales (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    product_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    region TEXT NOT NULL,
    revenue DECIMAL(10,2) NOT NULL,
    quantity INTEGER NOT NULL,
    quarter TEXT NOT NULL,
    transaction_date DATE NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- Customers table
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    industry TEXT,
    employee_count INTEGER,
    created_date DATE NOT NULL
);

-- Customer quarterly spend summary
CREATE TABLE IF NOT EXISTS customer_quarterly_spend (
    customer_id TEXT NOT NULL,
    quarter TEXT NOT NULL,
    total_spend DECIMAL(10,2) NOT NULL,
    transaction_count INTEGER NOT NULL,
    PRIMARY KEY (customer_id, quarter),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL
);

-- Product metrics (for conversion rates)
CREATE TABLE IF NOT EXISTS product_metrics (
    product_id TEXT NOT NULL,
    quarter TEXT NOT NULL,
    visits INTEGER NOT NULL,
    conversions INTEGER NOT NULL,
    PRIMARY KEY (product_id, quarter),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_sales_quarter ON sales(quarter);
CREATE INDEX IF NOT EXISTS idx_sales_region ON sales(region);
CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales(customer_id);
CREATE INDEX IF NOT EXISTS idx_sales_product ON sales(product_id);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(transaction_date);
