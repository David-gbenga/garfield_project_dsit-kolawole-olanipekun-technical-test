"""Seed database with realistic sample data."""

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path


def seed_database(db_path: str = "data/garfield.db"):
    """Seed SQLite database with realistic BI data.

    Generates:
    - 25 customers across 5 industries
    - 12 products across 4 categories
    - ~2,000 sales transactions across 5 quarters
    - Realistic seasonal patterns and trends
    - Regional performance variations
    """

    # Keep seeded data deterministic so tests and walkthrough values are reproducible.
    random.seed(3)

    # Ensure data directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Load and execute schema
    schema_path = Path(__file__).parent / "schema.sql"
    with open(schema_path) as f:
        cursor.executescript(f.read())

    # Clear existing data
    cursor.execute("DELETE FROM product_metrics")
    cursor.execute("DELETE FROM customer_quarterly_spend")
    cursor.execute("DELETE FROM sales")
    cursor.execute("DELETE FROM products")
    cursor.execute("DELETE FROM customers")

    print("Seeding database with realistic data...")

    # Seed customers (25 total across industries)
    customers = [
        # Technology companies
        ("CUST001", "TechVision Corp", "Technology", 2500),
        ("CUST002", "DataStream Inc", "Technology", 450),
        ("CUST003", "CloudFirst Solutions", "Technology", 1200),
        ("CUST004", "AI Innovations Ltd", "Technology", 380),
        ("CUST005", "DevOps Masters", "Technology", 650),
        # Manufacturing companies
        ("CUST006", "Industrial Solutions", "Manufacturing", 8000),
        ("CUST007", "Precision Parts Co", "Manufacturing", 3500),
        ("CUST008", "Assembly Line Systems", "Manufacturing", 5200),
        ("CUST009", "Quality Manufacturing", "Manufacturing", 2800),
        # Finance companies
        ("CUST010", "Global Bank Group", "Finance", 15000),
        ("CUST011", "Investment Partners", "Finance", 4500),
        ("CUST012", "Financial Advisory", "Finance", 1200),
        ("CUST013", "Asset Management Co", "Finance", 2200),
        # Retail companies
        ("CUST014", "Retail Dynamics", "Retail", 1200),
        ("CUST015", "Consumer Goods Plus", "Retail", 850),
        ("CUST016", "E-Commerce Leaders", "Retail", 600),
        ("CUST017", "Marketplace Connect", "Retail", 320),
        ("CUST018", "Local Retail Chain", "Retail", 180),
        # Services companies
        ("CUST019", "Professional Services", "Services", 2800),
        ("CUST020", "Consulting Experts", "Services", 1500),
        ("CUST021", "Business Solutions", "Services", 950),
        ("CUST022", "Advisory Group", "Services", 680),
        ("CUST023", "Support Services Inc", "Services", 420),
        ("CUST024", "Regional Consulting", "Services", 280),
        ("CUST025", "Small Business Help", "Services", 95),
    ]

    for cust_id, name, industry, emp_count in customers:
        # Customers joined at different times
        months_ago = random.randint(6, 36)
        created = date(2021, 1, 1) + timedelta(days=months_ago * 30)
        cursor.execute(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?)",
            (cust_id, name, industry, emp_count, created.isoformat()),
        )

    # Seed products (12 products across categories)
    products = [
        ("PROD001", "Enterprise Widget Pro", "Widgets", 2499.99),
        ("PROD002", "Standard Widget", "Widgets", 499.99),
        ("PROD003", "Widget Lite", "Widgets", 149.99),
        ("PROD004", "Premium Gadget Plus", "Gadgets", 1999.99),
        ("PROD005", "Smart Gadget", "Gadgets", 899.99),
        ("PROD006", "Basic Gadget", "Gadgets", 299.99),
        ("PROD007", "Professional Tool Master", "Tools", 1499.99),
        ("PROD008", "Advanced Tool Kit", "Tools", 799.99),
        ("PROD009", "Standard Tool Set", "Tools", 349.99),
        ("PROD010", "Ultimate Device Ultra", "Devices", 4999.99),
        ("PROD011", "Advanced Device", "Devices", 2499.99),
        ("PROD012", "Starter Device", "Devices", 999.99),
    ]

    for prod_id, name, category, price in products:
        cursor.execute("INSERT INTO products VALUES (?, ?, ?, ?)", (prod_id, name, category, price))

    # Seed sales transactions with realistic patterns
    regions = ["North", "South", "East", "West"]
    quarters = ["Q1-2023", "Q2-2023", "Q3-2023", "Q4-2023", "Q1-2024"]

    # Customer spending patterns (some customers spend more)
    customer_tiers = {
        # Enterprise customers (high spend)
        "CUST006": 3.0,
        "CUST010": 2.8,
        "CUST001": 2.5,
        "CUST008": 2.2,
        # Mid-market customers
        "CUST003": 1.5,
        "CUST007": 1.4,
        "CUST011": 1.3,
        "CUST019": 1.2,
        # Small customers (lower spend)
        "CUST018": 0.5,
        "CUST025": 0.4,
        "CUST009": 0.6,
    }

    # Product popularity (some products sell better)
    product_weights = {
        "PROD001": 2.0,  # Enterprise Widget very popular
        "PROD010": 1.8,  # Ultimate Device popular
        "PROD004": 1.5,  # Premium Gadget
        "PROD002": 1.3,  # Standard Widget
    }

    # Regional performance (some regions stronger)
    regional_multipliers = {
        "North": 1.3,
        "East": 1.1,
        "South": 0.9,
        "West": 1.0,
    }

    # Seasonal patterns (Q4 is holiday season)
    seasonal_multipliers = {
        "Q1-2023": 0.9,
        "Q2-2023": 1.0,
        "Q3-2023": 1.1,
        "Q4-2023": 1.4,  # Holiday boost
        "Q1-2024": 1.2,  # Growth trend
    }

    transaction_id = 1
    for quarter_idx, quarter in enumerate(quarters):
        # More transactions in later quarters (business growth)
        base_transactions = 250 + (quarter_idx * 50)
        num_transactions = random.randint(base_transactions, base_transactions + 100)

        # Determine date range for quarter
        year = int(quarter.split("-")[1])
        q = int(quarter.split("-")[0][1])
        start_month = (q - 1) * 3 + 1

        for _ in range(num_transactions):
            # Weighted customer selection (enterprise customers buy more often)
            customer = random.choice(customers)
            customer_multiplier = customer_tiers.get(customer[0], 1.0)

            # Weighted product selection
            product = random.choices(
                products, weights=[product_weights.get(p[0], 1.0) for p in products]
            )[0]

            # Weighted region selection
            region = random.choices(regions, weights=[regional_multipliers[r] for r in regions])[0]

            # Calculate quantity (enterprise customers buy larger quantities)
            if customer_multiplier > 2.0:
                quantity = random.choices([1, 2, 3, 5, 10, 20], weights=[10, 15, 20, 25, 20, 10])[0]
            elif customer_multiplier > 1.5:
                quantity = random.choices([1, 2, 3, 5, 10], weights=[15, 25, 30, 20, 10])[0]
            else:
                quantity = random.choices([1, 2, 3, 5], weights=[40, 30, 20, 10])[0]

            # Calculate revenue with all multipliers
            base_revenue = quantity * product[3]
            seasonal_mult = seasonal_multipliers[quarter]
            regional_mult = regional_multipliers[region]

            revenue = base_revenue * seasonal_mult * regional_mult * random.uniform(0.95, 1.05)
            revenue = round(revenue, 2)

            # Random date within quarter
            month = random.randint(start_month, start_month + 2)
            day = random.randint(1, 28)
            trans_date = date(year, month, day)

            cursor.execute(
                """INSERT INTO sales
                   (transaction_id, customer_id, customer_name, product_id, product_name,
                    region, revenue, quantity, quarter, transaction_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    transaction_id,
                    customer[0],
                    customer[1],
                    product[0],
                    product[1],
                    region,
                    revenue,
                    quantity,
                    quarter,
                    trans_date.isoformat(),
                ),
            )
            transaction_id += 1

    # Seed customer_quarterly_spend (aggregated from sales)
    cursor.execute("""
        INSERT INTO customer_quarterly_spend (customer_id, quarter, total_spend, transaction_count)
        SELECT customer_id, quarter, SUM(revenue), COUNT(*)
        FROM sales
        GROUP BY customer_id, quarter
    """)

    # Seed product_metrics with realistic conversion patterns
    for product in products:
        # Premium products have lower conversion but higher revenue
        is_premium = (
            "Premium" in product[1] or "Enterprise" in product[1] or "Ultimate" in product[1]
        )

        for quarter in quarters:
            # Visits increase over time
            quarter_idx = quarters.index(quarter)
            base_visits = 1000 + (quarter_idx * 200)
            visits = random.randint(base_visits, base_visits + 500)

            # Conversion rates vary by product tier
            if is_premium:
                conversion_rate = random.uniform(0.08, 0.15)  # 8-15% for premium
            else:
                conversion_rate = random.uniform(0.15, 0.30)  # 15-30% for standard

            conversions = int(visits * conversion_rate)

            cursor.execute(
                "INSERT INTO product_metrics VALUES (?, ?, ?, ?)",
                (product[0], quarter, visits, conversions),
            )

    conn.commit()
    conn.close()

    print(f"✓ Database seeded successfully at {db_path}")
    print(f"  - {len(customers)} customers across {len(set(c[2] for c in customers))} industries")
    print(f"  - {len(products)} products across {len(set(p[2] for p in products))} categories")
    print(f"  - {transaction_id - 1} sales transactions")
    print(f"  - {len(products) * len(quarters)} product metrics records")
    print("  - Realistic patterns: seasonal trends, regional variations, customer tiers")


if __name__ == "__main__":
    seed_database()
