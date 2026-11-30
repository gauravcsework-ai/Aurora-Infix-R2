import sqlite3
import math
import json
from contextlib import contextmanager

@contextmanager
def get_db(db):
    """
    Create and manage an SQLite database connection.

    Opens a connection to the specified SQLite database, configures the
    connection to return rows as sqlite3.Row objects, and enables foreign
    key constraint enforcement.

    The connection is yielded to the caller. If the with block completes
    successfully, the transaction is committed. If an exception occurs, the
    transaction is rolled back. The connection is closed in either case.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file. If the database does not exist,
        SQLite creates it automatically.

    Yields
    ------
    sqlite3.Connection
        An SQLite database connection configured with:
        - A 30-second database lock timeout.
        - sqlite3.Row as the row factory.
        - Foreign key constraint enforcement enabled.

    Raises
    ------
    sqlite3.Error
        If a database operation, transaction commit, or rollback fails.

    Exception
        Re-raises any exception raised inside the with block after rolling back
        the current transaction.

    Notes
    -----
    - The timeout parameter is specified in seconds.
    - Foreign key enforcement is enabled separately for each connection.
    - Successful execution commits all pending transaction changes.
    - Failed execution rolls back uncommitted transaction changes.
    - The connection is automatically closed when the context exits.

    Examples
    --------
    Create a database connection and retrieve records:

    >>> with get_db("college.db") as conn:
    ...     students = conn.execute(
    ...         "SELECT * FROM students"
    ...     ).fetchall()
    ...     for student in students:
    ...         print(student["name"])

    Insert a record:

    >>> with get_db("college.db") as conn:
    ...     conn.execute(
    ...         "INSERT INTO students (name) VALUES (?)",
    ...         ("Rahul",)
    ...     )

    Rollback automatically if an exception occurs:

    >>> with get_db("college.db") as conn:
    ...     conn.execute(
    ...         "INSERT INTO students (name) VALUES (?)",
    ...         ("Amit",)
    ...     )
    ...     raise ValueError("Something went wrong")
    """
    conn = sqlite3.connect(db, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db(db):
    """
    Initialize the SQLite database and create all inventory, sales, customer,
    payment, udhaar, refund, and expense tables.

    Creates the database schema using `CREATE TABLE IF NOT EXISTS`, so existing
    tables are preserved. Also creates indexes to improve query performance.

    The function initializes the following tables:

    1. `products`
       Stores the product catalogue, including product names, variants, selling
       prices, and selling price units.

    2. `purchase_batches`
       Stores individual product purchase batches, including purchased quantity,
       remaining stock, purchase rate, total amount, and purchase metadata.

    3. `stock_movements`
       Tracks inventory movements such as purchases, sales, returns, damage,
       opening stock, and stock adjustments.

    4. `customers`
       Stores customer information, including names and phone numbers.

    5. `sale_transactions`
       Stores sales bills, customer references, total amounts, payment details,
       outstanding dues, and cancellation status.

    6. `sale_items`
       Stores individual products sold in each transaction, including
       quantities, selling prices, and cost amounts.

    7. `sale_payments`
       Stores individual payments received against sales, including payment
       amounts, modes, and reference notes.

    8. `udhaar`
       Maintains the customer credit ledger, recording credits, payments, and
       adjustments associated with sales.

    9. `sale_refunds`
       Stores refunds issued against cancelled or returned sales, including
       refund amounts and payment methods.

    10. `expenses`
        Stores business expenses such as electricity bills, water bills, rent,
        transportation, and maintenance.

    Indexes are created on frequently queried columns to improve retrieval
    performance for `products`, `purchases`, `stock movements`, `customers`,
    `sales`, `payments`, `udhaar`, `refunds`, and `expenses`.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

        If the database file does not exist, SQLite creates it automatically
        when the connection is opened.

    Returns
    -------
    None
        This function does not return a value. It creates the database tables
        and indexes, commits the changes through the `get_db()` context manager,
        and prints the initialized database path.

    Raises
    ------
    sqlite3.Error
        If a database operation, table creation, index creation, or transaction
        commit fails.

    Exception
        Any exception raised during database initialization is propagated after
        the transaction is rolled back by `get_db()`.

    Notes
    -----
    - Uses `get_db()` to manage database connections and transactions.
    - Enables SQLite foreign key enforcement through `get_db()`.
    - Uses `CREATE TABLE IF NOT EXISTS` to avoid recreating existing tables.
    - Uses `CREATE INDEX IF NOT EXISTS` to avoid duplicate indexes.
    - Existing table structures are not modified or migrated.
    - Foreign key relationships connect `products`, `purchase batches`,
      `stock movements`, `customers`, `sales`, `sale items`, `payments`,
      `udhaar entries`, and `refunds`.
    - Sale transactions support `PAID`, `PARTIAL`, and `UDHAAR` payment statuses.
    - Payment methods supported are `CASH`, `UPI`, `CARD`, and `OTHER`.
    - Stock movements support `OPENING_STOCK`, `PURCHASE`, `SALE`, `SALE_RETURN`,
      `DAMAGE`, `STOCK_ADJUSTMENT`, and `SALE_CANCELLED`.
    - Udhaar entries support `CREDIT`, `PAYMENT`, and `ADJUSTMENT`.
    - Sale refunds are stored separately from original payments to preserve
      financial history.
    - Expenses are maintained separately from purchases and sales.

    Examples
    --------
    Initialize a database:

    >>> init_db("shop.db")
    Database initialized: shop.db

    Initialize using pathlib.Path:

    >>> from pathlib import Path
    >>> db = Path("data/shop.db")
    >>> init_db(db)

    Initialize and subsequently retrieve products:

    >>> init_db("shop.db")
    >>> with get_db("shop.db") as conn:
    ...     products = conn.execute(
    ...         "SELECT * FROM products"
    ...     ).fetchall()
    """
    with get_db(db) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE,
            variant_name TEXT,
            selling_price REAL NOT NULL CHECK(selling_price >= 0),
            selling_price_unit TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(name, variant_name, selling_price, selling_price_unit)
        );

        CREATE TABLE IF NOT EXISTS purchase_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            quantity_unit TEXT NOT NULL,
            remaining_qty REAL NOT NULL CHECK(remaining_qty >= 0 AND remaining_qty <= quantity),
            rate REAL NOT NULL CHECK(rate >= 0),
            rate_unit TEXT NOT NULL,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            original_transcript TEXT,
            language TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );

        CREATE INDEX IF NOT EXISTS idx_purchase_product ON purchase_batches(product_id);
        CREATE INDEX IF NOT EXISTS idx_purchase_created ON purchase_batches(created_at);

        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            batch_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL CHECK(
                movement_type IN (
                    'OPENING_STOCK',
                    'PURCHASE',
                    'SALE',
                    'SALE_RETURN',
                    'DAMAGE',
                    'STOCK_ADJUSTMENT',
                    'SALE_CANCELLED'
                )
            ),
            quantity_delta REAL NOT NULL CHECK(quantity_delta != 0),
            reference_id TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_id) REFERENCES products(id),
            FOREIGN KEY(batch_id) REFERENCES purchase_batches(id)
        );

        CREATE INDEX IF NOT EXISTS idx_movements_product ON stock_movements(product_id);
        CREATE INDEX IF NOT EXISTS idx_movements_created ON stock_movements(created_at);
        CREATE INDEX IF NOT EXISTS idx_movements_batch ON stock_movements(batch_id);

        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            phone TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_customers_name ON customers(name);
        CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers(phone);

        CREATE TABLE IF NOT EXISTS sale_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            amount_paid REAL NOT NULL DEFAULT 0 CHECK(amount_paid >= 0),
            due_amount REAL NOT NULL DEFAULT 0 CHECK(due_amount >= 0),
            payment_status TEXT NOT NULL CHECK(payment_status IN ('PAID', 'PARTIAL', 'UDHAAR')),
            payment_mode TEXT CHECK(payment_mode IS NULL OR payment_mode IN ('CASH', 'UPI', 'CARD', 'OTHER')),
            status TEXT NOT NULL DEFAULT 'COMPLETED' CHECK(status IN ('COMPLETED', 'CANCELLED')),
            original_transcript TEXT,
            language TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            cancelled_at TEXT,
            FOREIGN KEY(customer_id) REFERENCES customers(id),
            CHECK(ABS(total_amount - amount_paid - due_amount) < 0.01),
            CHECK((payment_status = 'PAID' AND due_amount = 0) OR (payment_status = 'PARTIAL' AND amount_paid > 0 AND due_amount > 0) OR (payment_status = 'UDHAAR' AND amount_paid = 0 AND due_amount > 0)),
            CHECK((amount_paid = 0 AND payment_mode IS NULL) OR (amount_paid > 0 AND payment_mode IS NOT NULL)),
            CHECK(due_amount = 0 OR customer_id IS NOT NULL),
            CHECK((status = 'COMPLETED' AND cancelled_at IS NULL) OR (status = 'CANCELLED' AND cancelled_at IS NOT NULL))
        );

        CREATE INDEX IF NOT EXISTS idx_sales_customer ON sale_transactions(customer_id);
        CREATE INDEX IF NOT EXISTS idx_sales_created ON sale_transactions(created_at);
        CREATE INDEX IF NOT EXISTS idx_sales_status ON sale_transactions(status);

        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            quantity_unit TEXT NOT NULL,
            selling_price REAL NOT NULL CHECK(selling_price >= 0),
            selling_price_unit TEXT NOT NULL,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            cost_amount REAL NOT NULL DEFAULT 0 CHECK(cost_amount >= 0),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(sale_id) REFERENCES sale_transactions(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );

        CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
        CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id);

        CREATE TABLE IF NOT EXISTS sale_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            payment_mode TEXT NOT NULL CHECK(payment_mode IN ('CASH', 'UPI', 'CARD', 'OTHER')),
            reference_note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(sale_id) REFERENCES sale_transactions(id)
        );

        CREATE INDEX IF NOT EXISTS idx_sale_payments_sale ON sale_payments(sale_id);
        CREATE INDEX IF NOT EXISTS idx_sale_payments_created ON sale_payments(created_at);

        CREATE TABLE IF NOT EXISTS udhaar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            sale_id INTEGER NOT NULL,
            entry_type TEXT NOT NULL CHECK(entry_type IN ('CREDIT', 'PAYMENT', 'ADJUSTMENT')),
            amount REAL NOT NULL CHECK(amount > 0),
            payment_mode TEXT,
            description TEXT,
            original_transcript TEXT,
            language TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES customers(id),
            FOREIGN KEY(sale_id) REFERENCES sale_transactions(id),
            CHECK(payment_mode IS NULL OR payment_mode IN ('CASH', 'UPI', 'CARD', 'OTHER')),
            CHECK ((entry_type = 'PAYMENT' AND payment_mode IS NOT NULL) OR (entry_type != 'PAYMENT' AND payment_mode IS NULL))
        );

        CREATE INDEX IF NOT EXISTS idx_udhaar_customer ON udhaar(customer_id);
        CREATE INDEX IF NOT EXISTS idx_udhaar_created ON udhaar(created_at);
        CREATE INDEX IF NOT EXISTS idx_udhaar_sale ON udhaar(sale_id);

        CREATE TABLE IF NOT EXISTS sale_refunds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            payment_mode TEXT NOT NULL CHECK(
                payment_mode IN ('CASH', 'UPI', 'CARD', 'OTHER')
            ),
            reference_note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(sale_id) REFERENCES sale_transactions(id)
        );

        CREATE INDEX IF NOT EXISTS idx_sale_refunds_sale ON sale_refunds(sale_id);

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL CHECK(amount > 0),
            payment_mode TEXT CHECK(payment_mode IS NULL OR payment_mode IN ('CASH', 'UPI', 'CARD', 'OTHER')),
            original_transcript TEXT,
            language TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_expenses_created ON expenses(created_at);
        CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category);
        """)

def add_purchase(
    db,
    *,
    name,
    quantity,
    quantity_unit,
    rate,
    rate_unit,
    variant_name=None,
    original_transcript=None,
    language=None,
    reference_id=None,
    notes=None
):
    """
    Add a product purchase and record its stock movement.

    Creates a product if it does not already exist. If the product exists,
    reuses its ID. A new purchase batch is created for every purchase, and
    the corresponding stock movement is recorded.

    Product identification is based on name, variant name, selling price
    and selling price unit.

    For a newly created product, the stock movement type is `OPENING_STOCK`.
    For an existing product, the movement type is `PURCHASE`.

    The purchase, product creation, and stock movement are performed within
    a single database transaction.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    name : str
        Name of the purchased product.

        Product names are matched without case sensitivity.

    quantity : float or int
        Purchased quantity.

        Must be greater than zero.

    quantity_unit : str
        Unit of the purchased quantity.

        Examples: 'kg', 'g', 'litre', 'piece', 'packet'.

    rate : float or int
        Purchase rate per quantity unit.

        Must be greater than or equal to zero.

        Also used as the product's selling price when creating a new product.

    rate_unit : str
        Unit associated with the purchase rate.

        Used as the product's selling_price_unit when creating a new product.

    variant_name : str, optional
        Product variant or specification.

        Examples: '1kg packet', 'Small', 'Premium'.

        Defaults to None.

    original_transcript : str, optional
        Original voice transcription or text from which the purchase information
        was extracted.

        Defaults to None.

    language : str, optional
        Language of the original transcript.

        Defaults to None.

    reference_id : str, optional
        External reference associated with the stock movement.

        Can be used to link the movement to an invoice, purchase receipt, or
        another external record.

        Defaults to None.

    notes : str, optional
        Additional notes about the stock movement.

        Defaults to None.

    Returns
    -------
    dict
        Dictionary containing the IDs of the created or referenced database
        records.

        Keys
        ----
        product_id : int
            ID of the existing or newly created product.

        batch_id : int
            ID of the newly created purchase batch.

        movement_id : int
            ID of the newly created stock movement.

    Raises
    ------
    sqlite3.Error
        If a database operation, constraint validation, or transaction commit
        fails.

        The get_db() context manager rolls back the transaction if an exception
        occurs.

    Exception
        Any other exception raised during execution is propagated after rolling
        back the transaction.

    Notes
    -----
    - Every purchase creates a new purchase_batches record.
    - Existing products reuse their existing product ID.
    - New products are automatically inserted into products.
    - Product matching uses name, variant_name, selling_price, and
      selling_price_unit.
    - Product names are matched case-insensitively.
    - NULL variant names are matched using SQLite's IS operator.
    - A newly created product receives an OPENING_STOCK movement.
    - An existing product receives a PURCHASE movement.
    - The entire purchase operation is transactional.
    - remaining_qty is initialized to the purchased quantity.
    - total_amount is calculated as quantity multiplied by rate.
    - A stock movement is created for the full purchased quantity.
    - The function does not update the selling price of an existing product.
    - The function assumes quantity_unit and rate_unit are compatible for
      calculating total_amount.

    Examples
    --------
    Add a new product:

    >>> result = add_purchase(
    ...     "shop.db",
    ...     name="Rice",
    ...     quantity=50,
    ...     quantity_unit="kg",
    ...     rate=60,
    ...     rate_unit="kg"
    ... )
    >>> print(result)
    {
        'product_id': 1,
        'batch_id': 1,
        'movement_id': 1
    }

    Add another purchase of an existing product:

    >>> result = add_purchase(
    ...     "shop.db",
    ...     name="Rice",
    ...     quantity=25,
    ...     quantity_unit="kg",
    ...     rate=60,
    ...     rate_unit="kg",
    ...     notes="Additional rice purchase"
    ... )

    Add a product with a variant:

    >>> result = add_purchase(
    ...     "shop.db",
    ...     name="Cooking Oil",
    ...     variant_name="1 Litre",
    ...     quantity=20,
    ...     quantity_unit="bottle",
    ...     rate=120,
    ...     rate_unit="bottle",
    ...     reference_id="INV-001",
    ...     notes="Monthly stock purchase"
    ... )

    Add a purchase with transcript metadata:

    >>> result = add_purchase(
    ...     "shop.db",
    ...     name="Sugar",
    ...     quantity=30,
    ...     quantity_unit="kg",
    ...     rate=45,
    ...     rate_unit="kg",
    ...     original_transcript="Purchased 30 kg sugar at 45 rupees",
    ...     language="en"
    ... )
    """
    with get_db(db) as conn:
        product = conn.execute(
            """
            SELECT id
            FROM products
            WHERE name = ? COLLATE NOCASE
                AND variant_name IS ?
                AND selling_price = ?
                AND selling_price_unit = ?
            """,
            (
                name,
                variant_name,
                rate,
                rate_unit
            )
        ).fetchone()
        if not product:
            product_id = conn.execute(
                """
                INSERT INTO products (
                    name,
                    variant_name,
                    selling_price,
                    selling_price_unit
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    name,
                    variant_name,
                    rate,
                    rate_unit
                )
            ).lastrowid
            movement_type = "OPENING_STOCK"
        else:
            product_id = product["id"]
            movement_type = "PURCHASE"
        batch_id = conn.execute(
            """
            INSERT INTO purchase_batches (
                product_id,
                quantity,
                quantity_unit,
                remaining_qty,
                rate,
                rate_unit,
                total_amount,
                original_transcript,
                language
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                product_id,
                quantity,
                quantity_unit,
                quantity,
                rate,
                rate_unit,
                quantity * rate,
                original_transcript,
                language
            )
        ).lastrowid
        movement_id = conn.execute(
            """
            INSERT INTO stock_movements (
                product_id,
                batch_id,
                movement_type,
                quantity_delta,
                reference_id,
                notes
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                product_id,
                batch_id,
                movement_type,
                quantity,
                reference_id,
                notes
            )
        ).lastrowid
        return {
            "product_id": product_id,
            "batch_id": batch_id,
            "movement_id": movement_id
        }

def update_selling_price(db, product_id, selling_price, selling_price_unit):
    """
    Update the selling price of an existing product and merge duplicate products
    if a matching product already exists.

    Retrieves the product using its ID and checks whether another product exists
    with the same name, variant, selling price, and selling price unit.

    If a duplicate product is found, all purchase batches and stock movements
    associated with the duplicate product are reassigned to the specified product
    ID. The duplicate product is then deleted.

    Finally, the selling price and selling price unit of the specified product
    are updated.

    All operations are performed within a single database transaction.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    product_id : int
        ID of the product whose selling price needs to be updated.

        Raises ValueError if the product does not exist.

    selling_price : float or int
        New selling price of the product.

        Must be greater than or equal to zero.

    selling_price_unit : str
        Unit associated with the new selling price.

        Examples: 'kg', 'g', 'litre', 'piece', 'packet'.

    Returns
    -------
    dict
        Dictionary containing the result of the price update and duplicate
        product merge operation.

        Keys
        ----
        product_id : int
            ID of the product whose selling price was updated.

        merged_product_id : int or None
            ID of the duplicate product that was merged and deleted.

            Returns None if no duplicate product was found.

        merged : bool
            Indicates whether a duplicate product was found and merged.

            True if a duplicate was merged.
            False if no duplicate was found.

    Raises
    ------
    ValueError
        If the specified product ID does not exist.

    sqlite3.IntegrityError
        If the updated selling price or selling price unit violates database
        constraints.

    sqlite3.Error
        If a database operation or transaction commit fails.

        The get_db() context manager rolls back the transaction if an exception
        occurs.

    Exception
        Any other exception raised during execution is propagated after rolling
        back the transaction.

    Notes
    -----
    - The specified product ID is retained after merging.
    - Duplicate detection uses name, variant_name, selling_price, and
      selling_price_unit.
    - Product names are compared without case sensitivity.
    - Variant names are compared using SQLite's IS operator, allowing NULL
      variants to match.
    - Purchase batches belonging to the duplicate product are reassigned to the
      specified product ID.
    - Stock movements belonging to the duplicate product are reassigned to the
      specified product ID.
    - The duplicate product is deleted after reassignment.
    - The specified product's selling price and selling price unit are updated.
    - The updated_at timestamp is refreshed.
    - Purchase batch IDs and stock movement IDs are preserved.
    - Stock quantities, purchase rates, and historical sales records are not
      modified.
    - The operation is transactional.
    - Sale items are not reassigned because they reference the products table
      through a foreign key. If historical sale items reference the duplicate
      product, deletion can fail due to foreign key constraints.
    - The function does not update purchase_batches.rate or
      purchase_batches.rate_unit.

    Examples
    --------
    Update the selling price of a product:

    >>> result = update_selling_price(
    ...     "shop.db",
    ...     product_id=1,
    ...     selling_price=70,
    ...     selling_price_unit="kg"
    ... )
    >>> print(result)
    {
        'product_id': 1,
        'merged_product_id': None,
        'merged': False
    }

    Update the price when a duplicate product exists:

    >>> result = update_selling_price(
    ...     "shop.db",
    ...     product_id=1,
    ...     selling_price=75,
    ...     selling_price_unit="kg"
    ... )
    >>> print(result)
    {
        'product_id': 1,
        'merged_product_id': 5,
        'merged': True
    }

    Check whether a duplicate was merged:

    >>> if result["merged"]:
    ...     print(
    ...         f"Merged product {result['merged_product_id']} "
    ...         f"into product {result['product_id']}"
    ...     )
    """
    with get_db(db) as conn:
        product = conn.execute(
            """
            SELECT *
            FROM products
            WHERE id = ?
            """,
            (product_id,)
        ).fetchone()
        if not product:
            raise ValueError("Product not found")
        duplicate = conn.execute(
            """
            SELECT id
            FROM products
            WHERE name = ? COLLATE NOCASE
              AND variant_name IS ?
              AND selling_price = ?
              AND selling_price_unit = ?
              AND id != ?
            LIMIT 1
            """,
            (
                product["name"],
                product["variant_name"],
                selling_price,
                selling_price_unit,
                product_id
            )
        ).fetchone()
        if duplicate:
            duplicate_id = duplicate["id"]
            conn.execute(
                """
                UPDATE purchase_batches
                SET product_id = ?
                WHERE product_id = ?
                """,
                (product_id, duplicate_id)
            )
            conn.execute(
                """
                UPDATE stock_movements
                SET product_id = ?
                WHERE product_id = ?
                """,
                (product_id, duplicate_id)
            )
            conn.execute(
                """
                DELETE FROM products
                WHERE id = ?
                """,
                (duplicate_id,)
            )
        conn.execute(
            """
            UPDATE products
            SET selling_price = ?,
                selling_price_unit = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                selling_price,
                selling_price_unit,
                product_id
            )
        )
        return {
            "product_id": product_id,
            "merged_product_id": duplicate["id"] if duplicate else None,
            "merged": duplicate is not None
        }

def update_product(
    db,
    *,
    old_name,
    old_selling_price,
    old_selling_price_unit,
    new_name=None,
    new_variant_name=None,
    new_selling_price=None,
    new_selling_price_unit=None,
    old_variant_name=None
):
    """
    Update product details and merge duplicate products.

    Identifies an existing product using its original name, variant, selling
    price, and selling price unit.

    Updates the specified product details and checks whether another product
    already exists with the updated details.

    If a duplicate exists, all related purchase batches, stock movements, and
    sale items are reassigned to the original product before deleting the
    duplicate.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    old_name : str
        Existing product name used to identify the product.

    old_selling_price : float
        Existing selling price used to identify the product.

    old_selling_price_unit : str
        Existing selling price unit used to identify the product.

    old_variant_name : str, optional
        Existing variant name. Defaults to None.

    new_name : str, optional
        New product name. If omitted, retains the existing name.

    new_variant_name : str, optional
        New product variant. If omitted, uses the existing variant.

    new_selling_price : float, optional
        New selling price. If omitted, retains the existing price.

    new_selling_price_unit : str, optional
        New selling price unit. If omitted, retains the existing unit.

    Returns
    -------
    dict
        Dictionary containing the updated product information.

        Keys
        ----
        product_id : int
            ID of the updated product.

        merged_product_id : int or None
            ID of the duplicate product that was merged and deleted.

        merged : bool
            Whether a duplicate product was merged.

        name : str
            Updated product name.

        variant_name : str or None
            Updated product variant.

        selling_price : float
            Updated selling price.

        selling_price_unit : str
            Updated selling price unit.

    Raises
    ------
    ValueError
        If the original product does not exist.

    sqlite3.Error
        If a database operation or transaction fails.

    Notes
    -----
    - The original product ID is preserved.
    - Product identification uses the original four identifying fields.
    - Duplicate detection uses the updated four identifying fields.
    - Product names are matched case-insensitively.
    - Variant names are matched using SQLite's IS operator.
    - Purchase batches are reassigned when merging duplicates.
    - Stock movements are reassigned when merging duplicates.
    - Sale items are reassigned when merging duplicates.
    - Historical purchase and sales amounts are preserved.
    - The operation is transactional.

    Examples
    --------
    Rename a product:

    >>> update_product(
    ...     "shop.db",
    ...     old_name="Rice",
    ...     old_variant_name="Premium",
    ...     old_selling_price=60,
    ...     old_selling_price_unit="kg",
    ...     new_name="Basmati Rice"
    ... )

    Update selling price:

    >>> update_product(
    ...     "shop.db",
    ...     old_name="Rice",
    ...     old_variant_name="Premium",
    ...     old_selling_price=60,
    ...     old_selling_price_unit="kg",
    ...     new_selling_price=70
    ... )

    Update multiple fields:

    >>> update_product(
    ...     "shop.db",
    ...     old_name="Rice",
    ...     old_variant_name="Premium",
    ...     old_selling_price=60,
    ...     old_selling_price_unit="kg",
    ...     new_name="Basmati Rice",
    ...     new_variant_name="Super Premium",
    ...     new_selling_price=75,
    ...     new_selling_price_unit="kg"
    ... )
    """
    with get_db(db) as conn:
        product = conn.execute(
            """
            SELECT *
            FROM products
            WHERE name = ? COLLATE NOCASE
              AND variant_name IS ?
              AND selling_price = ?
              AND selling_price_unit = ?
            LIMIT 1
            """,
            (
                old_name,
                old_variant_name,
                old_selling_price,
                old_selling_price_unit
            )
        ).fetchone()
        if not product:
            raise ValueError("Product not found")
        product_id = product["id"]
        name = new_name if new_name is not None else product["name"]
        variant_name = (new_variant_name if new_variant_name is not None else product["variant_name"])
        selling_price = (new_selling_price if new_selling_price is not None else product["selling_price"])
        selling_price_unit = (new_selling_price_unit if new_selling_price_unit is not None else product["selling_price_unit"])
        duplicate = conn.execute(
            """
            SELECT id
            FROM products
            WHERE name = ? COLLATE NOCASE
              AND variant_name IS ?
              AND selling_price = ?
              AND selling_price_unit = ?
              AND id != ?
            LIMIT 1
            """,
            (
                name,
                variant_name,
                selling_price,
                selling_price_unit,
                product_id
            )
        ).fetchone()
        merged_product_id = None
        if duplicate:
            merged_product_id = duplicate["id"]
            conn.execute(
                """
                UPDATE purchase_batches
                SET product_id = ?
                WHERE product_id = ?
                """,
                (product_id, merged_product_id)
            )
            conn.execute(
                """
                UPDATE stock_movements
                SET product_id = ?
                WHERE product_id = ?
                """,
                (product_id, merged_product_id)
            )
            conn.execute(
                """
                UPDATE sale_items
                SET product_id = ?
                WHERE product_id = ?
                """,
                (product_id, merged_product_id)
            )
            conn.execute(
                """
                DELETE FROM products
                WHERE id = ?
                """,
                (merged_product_id,)
            )
        conn.execute(
            """
            UPDATE products
            SET name = ?,
                variant_name = ?,
                selling_price = ?,
                selling_price_unit = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                name,
                variant_name,
                selling_price,
                selling_price_unit,
                product_id
            )
        )
        return {
            "product_id": product_id,
            "merged_product_id": merged_product_id,
            "merged": merged_product_id is not None,
            "name": name,
            "variant_name": variant_name,
            "selling_price": selling_price,
            "selling_price_unit": selling_price_unit
        }

def adjust_stock(
    db,
    *,
    batch_id,
    movement_type,
    quantity,
    reference_id=None,
    notes=None
):
    """
    Adjust stock quantity for a specific purchase batch and record the
    corresponding stock movement.

    Supports two types of stock movements:

    1. `DAMAGE`
       Deducts a specified quantity from the remaining stock. The supplied
       quantity must be positive.

    2. `STOCK_ADJUSTMENT`
       Adjusts the remaining stock by a signed quantity. Positive values
       increase stock, while negative values decrease stock.

    Updates the remaining quantity in purchase_batches and creates a
    corresponding record in stock_movements.

    Both operations are performed within a single database transaction to
    maintain stock consistency.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    batch_id : int
        ID of the purchase batch whose stock needs adjustment.

        The batch must exist in purchase_batches.

    movement_type : str
        Type of stock movement to record.

        Supported values:

        'DAMAGE'
            Deducts stock due to damaged, spoiled, broken, expired, or
            otherwise unusable products.

        'STOCK_ADJUSTMENT'
            Manually increases or decreases stock to correct inventory
            discrepancies.

    quantity : float or int
        Quantity to damage or adjust.

        For DAMAGE:
            Must be greater than zero. The quantity is deducted automatically.

        For STOCK_ADJUSTMENT:
            Positive values increase stock.
            Negative values decrease stock.

        Zero is not allowed.

    reference_id : str, optional
        External reference associated with the stock movement.

        Can be used to reference a damage report, audit record, inventory check,
        or other external transaction.

        Defaults to None.

    notes : str, optional
        Additional explanation for the stock movement.

        Examples:
            'Expired products'
            'Broken packaging'
            'Physical stock verification'
            'Inventory correction'

        Defaults to None.

    Returns
    -------
    dict
        Dictionary containing details of the stock adjustment.

        Keys
        ----
        product_id : int
            ID of the product associated with the purchase batch.

        batch_id : int
            ID of the affected purchase batch.

        movement_id : int
            ID of the newly created stock movement record.

        movement_type : str
            Type of recorded stock movement.
            Either DAMAGE or STOCK_ADJUSTMENT.

        quantity_delta : float
            Signed quantity change applied to the batch.

            Negative values indicate stock deduction.
            Positive values indicate stock addition.

        previous_qty : float
            Remaining stock quantity before adjustment.

        remaining_qty : float
            Remaining stock quantity after adjustment.

    Raises
    ------
    ValueError
        If the movement type is not DAMAGE or STOCK_ADJUSTMENT.

    ValueError
        If the supplied quantity is zero.

    ValueError
        If DAMAGE is supplied with a negative quantity.

    ValueError
        If the specified purchase batch does not exist.

    ValueError
        If the adjustment would result in negative stock.

    ValueError
        If the adjustment would increase stock beyond the
        original purchase batch quantity.

    sqlite3.Error
        If a database operation, stock update, stock movement
        insertion, or transaction commit fails.

        The get_db() context manager rolls back the transaction
        if an exception occurs.

    Exception
        Any other exception raised during execution is propagated
        after rolling back the transaction.

    Notes
    -----
    - Only DAMAGE and STOCK_ADJUSTMENT movements are supported.
    - DAMAGE always decreases stock.
    - STOCK_ADJUSTMENT can increase or decrease stock.
    - Stock adjustments are performed on individual purchase batches.
    - The associated product ID is retrieved from the purchase batch.
    - The remaining_qty field in purchase_batches is updated.
    - Every successful adjustment creates a stock_movements record.
    - The quantity_delta field stores the signed stock change.
    - Stock cannot become negative.
    - Stock cannot exceed the original purchased quantity of a batch.
    - BEGIN IMMEDIATE acquires a reserved write lock before reading and
      modifying stock, helping prevent concurrent stock updates from
      overwriting each other.
    - The stock update and movement insertion are transactional.
    - Existing purchase quantities, purchase rates, and total purchase
      amounts are not modified.
    - A separate movement record is maintained for audit history.

    Examples
    --------
    Record damaged stock:

    >>> result = adjust_stock(
    ...     "shop.db",
    ...     batch_id=1,
    ...     movement_type="DAMAGE",
    ...     quantity=2,
    ...     notes="Two packets damaged"
    ... )

    Increase stock after physical verification:

    >>> result = adjust_stock(
    ...     "shop.db",
    ...     batch_id=1,
    ...     movement_type="STOCK_ADJUSTMENT",
    ...     quantity=5,
    ...     notes="Found five additional packets"
    ... )

    Decrease stock after physical verification:

    >>> result = adjust_stock(
    ...     "shop.db",
    ...     batch_id=1,
    ...     movement_type="STOCK_ADJUSTMENT",
    ...     quantity=-3,
    ...     notes="Stock discrepancy"
    ... )

    Check updated stock:

    >>> print(result["previous_qty"])
    20.0

    >>> print(result["remaining_qty"])
    18.0

    Check the recorded movement:

    >>> print(result["movement_type"])
    DAMAGE

    >>> print(result["quantity_delta"])
    -2.0
    """
    if movement_type not in ("DAMAGE", "STOCK_ADJUSTMENT"):
        raise ValueError("movement_type must be DAMAGE or STOCK_ADJUSTMENT")
    if quantity == 0:
        raise ValueError("Quantity cannot be zero")
    if movement_type == "DAMAGE" and quantity < 0:
        raise ValueError("Damage quantity must be positive")
    quantity_delta = (-quantity if movement_type == "DAMAGE" else quantity)
    with get_db(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        batch = conn.execute(
            """
            SELECT
                pb.*,
                p.name AS product_name,
                p.variant_name
            FROM purchase_batches pb
            JOIN products p ON p.id = pb.product_id
            WHERE pb.id = ?
            """,
            (batch_id,)
        ).fetchone()
        if not batch:
            raise ValueError("Purchase batch not found")
        current_qty = batch["remaining_qty"]
        new_qty = current_qty + quantity_delta
        if new_qty < 0:
            raise ValueError(f"Insufficient stock. Available: {current_qty}")
        if new_qty > batch["quantity"]:
            raise ValueError(
                f"Adjustment exceeds batch capacity. "
                f"Maximum available capacity: "
                f"{batch['quantity'] - current_qty}"
            )
        conn.execute(
            """
            UPDATE purchase_batches
            SET remaining_qty = ?
            WHERE id = ?
            """,
            (new_qty, batch_id)
        )
        cursor = conn.execute(
            """
            INSERT INTO stock_movements (
                product_id,
                batch_id,
                movement_type,
                quantity_delta,
                reference_id,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                batch["product_id"],
                batch_id,
                movement_type,
                quantity_delta,
                reference_id,
                notes
            )
        )
        return {
            "product_id": batch["product_id"],
            "batch_id": batch_id,
            "movement_id": cursor.lastrowid,
            "movement_type": movement_type,
            "quantity_delta": quantity_delta,
            "previous_qty": current_qty,
            "remaining_qty": new_qty
        }

def add_sale(
    db,
    *,
    items,
    customer_id=None,
    customer_name=None,
    customer_phone=None,
    amount_paid=0,
    payment_mode=None,
    reference_note=None,
    original_transcript=None,
    language=None
):
    """
    Create a sales bill containing multiple products and update all associated
    inventory, payment, and customer credit records.

    Creates a single sale transaction containing multiple sale items.
    Automatically identifies or creates a customer when customer information is
    provided.

    Uses FIFO (First In, First Out) batch allocation to determine which purchase
    batches supply the sold quantities.

    For every sale item, the function:
    - Validates the product and requested quantity.
    - Calculates the selling amount.
    - Allocates stock from the oldest available purchase batches.
    - Calculates the cost of goods sold using purchase batch rates.
    - Calculates the profit for the item.
    - Updates the remaining stock of allocated purchase batches.
    - Records SALE movements in stock_movements.

    Creates a single sale_transactions record for the entire bill.

    Depending on the payment amount, the function also:
    - Creates a PAID, PARTIAL, or UDHAAR transaction.
    - Records received payments in sale_payments.
    - Records outstanding customer credit in udhaar.

    All operations are performed within a single database transaction to maintain
    consistency across sales, inventory, payments, and customer credit records.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    items : list of dict
        List of products included in the sales bill.

        Each dictionary must contain the following keys:

        product_id : int
            ID of the product being sold.

        quantity : float or int
            Quantity of the product being sold.
            Must be greater than zero.

        quantity_unit : str
            Unit of the sold quantity.

            Examples: 'kg', 'g', 'litre', 'piece', 'packet'.

        selling_price : float or int
            Selling price per quantity unit.
            Must be greater than or equal to zero.

        selling_price_unit : str
            Unit associated with the selling price.

            Examples: 'kg', 'g', 'litre', 'piece', 'packet'.

        Example
        -------
        items = [
            {
                "product_id": 1,
                "quantity": 5,
                "quantity_unit": "kg",
                "selling_price": 80,
                "selling_price_unit": "kg"
            },
            {
                "product_id": 2,
                "quantity": 3,
                "quantity_unit": "piece",
                "selling_price": 20,
                "selling_price_unit": "piece"
            }
        ]

    customer_id : int, optional
        Existing customer ID.

        If provided, the customer must exist in the customers table.

        Cannot be provided together with customer_name.

        Defaults to None.

    customer_name : str, optional
        Name of the customer.

        If the customer already exists, their existing customer ID is reused.

        Otherwise, a new customer record is created.

        Required when the sale has an outstanding amount and customer_id is not
        provided.

        Defaults to None.

    customer_phone : str, optional
        Phone number of a newly created customer.

        Used only when customer_name is provided and the customer does not
        already exist.

        Defaults to None.

    amount_paid : float or int, optional
        Amount received from the customer at the time of sale.

        Must be greater than or equal to zero and cannot exceed the total bill
        amount.

        Defaults to 0.

    payment_mode : str, optional
        Payment method used to receive the payment.

        Supported values:

        'CASH'
            Cash payment.

        'UPI'
            UPI payment.

        'CARD'
            Card payment.

        'OTHER'
            Other payment method.

        Required when amount_paid is greater than zero.

        Must be None when amount_paid is zero.

        Defaults to None.

    reference_note : str, optional
        Additional reference associated with the payment.

        Can contain a UPI transaction ID, payment reference, receipt number,
        or other payment information.

        Stored in sale_payments.

        Defaults to None.

    original_transcript : str, optional
        Original voice transcription or text from which the sales information
        was extracted.

        Stored in sale_transactions and udhaar when applicable.

        Defaults to None.

    language : str, optional
        Language of the original transcript.

        Stored in sale_transactions and udhaar when applicable.

        Defaults to None.

    Returns
    -------
    dict
        Dictionary containing the generated bill, payment details, stock
        allocation information, and profit calculations.

        Keys
        ----
        sale_id : int
            ID of the newly created sales transaction.

        customer_id : int or None
            ID of the associated customer.

            None for fully paid anonymous sales.

        total_items : int
            Number of products included in the bill.

        total_amount : float
            Total bill amount calculated from all sale items.

        amount_paid : float
            Amount received from the customer.

        due_amount : float
            Outstanding amount owed by the customer.

        payment_status : str
            Payment status of the transaction.

            Possible values:

            'PAID'
                Entire bill amount has been received.

            'PARTIAL'
                Partial payment has been received.

            'UDHAAR'
                Entire bill amount remains outstanding.

        total_cost : float
            Total cost of goods sold across all bill items.

            Calculated using FIFO purchase batch rates.

        total_profit : float
            Total gross profit from the sale.

            Calculated as:

            total_amount - total_cost

        items : list of dict
            Details of individual products included in the bill.

            Each item contains:

            sale_item_id : int
                ID of the created sale_items record.

            product_id : int
                ID of the sold product.

            quantity : float
                Quantity sold.

            quantity_unit : str
                Unit of the sold quantity.

            selling_price : float
                Selling price per unit.

            selling_price_unit : str
                Selling price unit.

            total_amount : float
                Total selling amount for the item.

            cost_amount : float
                Total purchase cost of the allocated stock.

            profit : float
                Gross profit for the item.

            allocations : list of dict
                FIFO purchase batch allocations.

                Each allocation contains:

                batch_id : int
                    ID of the purchase batch used.

                quantity : float
                    Quantity deducted from the batch.

                cost_amount : float
                    Cost of the allocated quantity.

    Raises
    ------
    ValueError
        If no sale items are provided.

    ValueError
        If the payment amount is negative.

    ValueError
        If a valid payment mode is not provided when
        amount_paid is greater than zero.

    ValueError
        If payment_mode is provided when amount_paid is zero.

    ValueError
        If both customer_id and customer_name are provided.

    ValueError
        If the specified customer ID does not exist.

    ValueError
        If a product does not exist.

    ValueError
        If a sale quantity is zero or negative.

    ValueError
        If the selling price is negative.

    ValueError
        If payment exceeds the total bill amount.

    ValueError
        If an outstanding balance exists without an associated
        customer.

    ValueError
        If sufficient stock is unavailable for any product.

    sqlite3.Error
        If a database operation, constraint validation, or transaction commit
        fails.

        The get_db() context manager rolls back the transaction if an exception
        occurs.

    Exception
        Any other exception raised during execution is propagated after rolling
        back the transaction.

    Notes
    -----
    - A single sale transaction can contain multiple products.
    - Existing customers are identified case-insensitively.
    - New customers are created automatically when necessary.
    - Fully paid anonymous sales are supported.
    - Unpaid and partially paid sales require a customer.
    - FIFO allocation uses the oldest available purchase batches.
    - Batch allocation is performed separately for each sale item.
    - Only batches with remaining_qty greater than zero are used.
    - Purchase batch stock is reduced after successful allocation.
    - Every allocated batch receives a SALE stock movement.
    - SALE movement quantity_delta values are negative.
    - The sale transaction stores the overall bill amount.
    - Individual products are stored in sale_items.
    - Received payments are stored in sale_payments.
    - Outstanding amounts are recorded as CREDIT entries in udhaar.
    - Payment status is determined automatically.
    - Cost of goods sold is calculated from purchase batch rates.
    - Gross profit is calculated before operating expenses.
    - Historical purchase rates are not modified.
    - All database modifications are transactional.
    - Stock allocation and transaction creation are protected
      using BEGIN IMMEDIATE to prevent conflicting concurrent stock deductions.

    Examples
    --------
    Create a fully paid sales bill:

    >>> items = [
    ...     {
    ...         "product_id": 1,
    ...         "quantity": 5,
    ...         "quantity_unit": "kg",
    ...         "selling_price": 80,
    ...         "selling_price_unit": "kg"
    ...     }
    ... ]

    >>> bill = add_sale(
    ...     "shop.db",
    ...     items=items,
    ...     amount_paid=400,
    ...     payment_mode="CASH"
    ... )

    Create a partially paid bill for an existing customer:

    >>> bill = add_sale(
    ...     "shop.db",
    ...     items=items,
    ...     customer_id=1,
    ...     amount_paid=200,
    ...     payment_mode="UPI",
    ...     reference_note="UPI-12345"
    ... )

    Create a credit sale for a new customer:

    >>> bill = add_sale(
    ...     "shop.db",
    ...     items=items,
    ...     customer_name="Rahul",
    ...     customer_phone="9876543210",
    ...     amount_paid=0
    ... )

    Create a bill containing multiple products:

    >>> bill = add_sale(
    ...     "shop.db",
    ...     items=[
    ...         {
    ...             "product_id": 1,
    ...             "quantity": 5,
    ...             "quantity_unit": "kg",
    ...             "selling_price": 80,
    ...             "selling_price_unit": "kg"
    ...         },
    ...         {
    ...             "product_id": 2,
    ...             "quantity": 2,
    ...             "quantity_unit": "piece",
    ...             "selling_price": 50,
    ...             "selling_price_unit": "piece"
    ...         }
    ...     ],
    ...     customer_name="Amit",
    ...     amount_paid=300,
    ...     payment_mode="CASH"
    ... )

    Access bill information:

    >>> print(bill["sale_id"])
    >>> print(bill["total_amount"])
    >>> print(bill["amount_paid"])
    >>> print(bill["due_amount"])
    >>> print(bill["payment_status"])
    >>> print(bill["total_profit"])

    Display individual product profits:

    >>> for item in bill["items"]:
    ...     print(
    ...         item["product_id"],
    ...         item["quantity"],
    ...         item["total_amount"],
    ...         item["cost_amount"],
    ...         item["profit"]
    ...     )

    Inspect FIFO allocations:

    >>> for item in bill["items"]:
    ...     for allocation in item["allocations"]:
    ...         print(
    ...             allocation["batch_id"],
    ...             allocation["quantity"],
    ...             allocation["cost_amount"]
    ...         )
    """
    if not items:
        raise ValueError("At least one sale item is required")
    if amount_paid < 0:
        raise ValueError("Payment cannot be negative")
    if amount_paid > 0 and payment_mode not in ("CASH", "UPI", "CARD", "OTHER"):
        raise ValueError("Valid payment mode is required")
    if amount_paid == 0 and payment_mode is not None:
        raise ValueError("Payment mode must be None when unpaid")
    if customer_id and customer_name:
        raise ValueError("Provide customer_id or customer_name, not both")
    with get_db(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if customer_id is not None:
            customer = conn.execute("SELECT id FROM customers WHERE id = ?", (customer_id,)).fetchone()
            if not customer:
                raise ValueError("Customer not found")
        elif customer_name:
            customer = conn.execute(
                """
                SELECT id FROM customers
                WHERE name = ? COLLATE NOCASE
                """,
                (customer_name,)
            ).fetchone()
            if customer:
                customer_id = customer["id"]
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO customers (name, phone)
                    VALUES (?, ?)
                    """,
                    (customer_name, customer_phone)
                )
                customer_id = cursor.lastrowid
        prepared_items = []
        total_amount = 0
        for item in items:
            product_id = item["product_id"]
            quantity = item["quantity"]
            quantity_unit = item["quantity_unit"]
            selling_price = item["selling_price"]
            selling_price_unit = item["selling_price_unit"]
            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero")
            if selling_price < 0:
                raise ValueError("Selling price cannot be negative")
            product = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
            if not product:
                raise ValueError(f"Product {product_id} not found")
            item_total = quantity * selling_price
            total_amount += item_total
            prepared_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "quantity_unit": quantity_unit,
                "selling_price": selling_price,
                "selling_price_unit": selling_price_unit,
                "total_amount": item_total
            })
        if amount_paid > total_amount:
            raise ValueError("Payment cannot exceed bill amount")
        due_amount = total_amount - amount_paid
        if due_amount > 0 and customer_id is None:
            raise ValueError("Customer is required for unpaid or partial sales")
        if due_amount == 0:
            payment_status = "PAID"
        elif amount_paid > 0:
            payment_status = "PARTIAL"
        else:
            payment_status = "UDHAAR"
        for item in prepared_items:
            batches = conn.execute(
                """
                SELECT *
                FROM purchase_batches
                WHERE product_id = ?
                  AND quantity_unit = ?
                  AND rate_unit = ?
                  AND remaining_qty > 0
                ORDER BY created_at ASC, id ASC
                """,
                (
                    item["product_id"],
                    item["quantity_unit"],
                    item["quantity_unit"]
                )
            ).fetchall()
            available = sum(batch["remaining_qty"] for batch in batches)
            if available < item["quantity"]:
                raise ValueError(
                    f"Insufficient stock for product "
                    f"{item['product_id']}. "
                    f"Available: {available}, "
                    f"Requested: {item['quantity']}"
                )
            remaining = item["quantity"]
            allocations = []
            cost_amount = 0
            for batch in batches:
                if remaining <= 0:
                    break
                used = min(batch["remaining_qty"], remaining)
                batch_cost = used * batch["rate"]
                allocations.append({
                    "batch_id": batch["id"],
                    "quantity": used,
                    "cost_amount": batch_cost
                })
                cost_amount += batch_cost
                remaining -= used
            item["allocations"] = allocations
            item["cost_amount"] = cost_amount
        cursor = conn.execute(
            """
            INSERT INTO sale_transactions (
                customer_id,
                total_amount,
                amount_paid,
                due_amount,
                payment_status,
                payment_mode,
                original_transcript,
                language
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                total_amount,
                amount_paid,
                due_amount,
                payment_status,
                payment_mode,
                original_transcript,
                language
            )
        )
        sale_id = cursor.lastrowid
        bill_items = []
        for item in prepared_items:
            cursor = conn.execute(
                """
                INSERT INTO sale_items (
                    sale_id,
                    product_id,
                    quantity,
                    quantity_unit,
                    selling_price,
                    selling_price_unit,
                    total_amount,
                    cost_amount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_id,
                    item["product_id"],
                    item["quantity"],
                    item["quantity_unit"],
                    item["selling_price"],
                    item["selling_price_unit"],
                    item["total_amount"],
                    item["cost_amount"]
                )
            )
            sale_item_id = cursor.lastrowid
            for allocation in item["allocations"]:
                batch_id = allocation["batch_id"]
                used = allocation["quantity"]
                conn.execute(
                    """
                    UPDATE purchase_batches
                    SET remaining_qty = remaining_qty - ?
                    WHERE id = ?
                    """,
                    (used, batch_id)
                )
                conn.execute(
                    """
                    INSERT INTO stock_movements (
                        product_id,
                        batch_id,
                        movement_type,
                        quantity_delta,
                        reference_id,
                        notes
                    )
                    VALUES (?, ?, 'SALE', ?, ?, ?)
                    """,
                    (
                        item["product_id"],
                        batch_id,
                        -used,
                        str(sale_id),
                        f"Sale #{sale_id}"
                    )
                )
            bill_items.append({
                "sale_item_id": sale_item_id,
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "quantity_unit": item["quantity_unit"],
                "selling_price": item["selling_price"],
                "selling_price_unit": item["selling_price_unit"],
                "total_amount": item["total_amount"],
                "cost_amount": item["cost_amount"],
                "profit": item["total_amount"] - item["cost_amount"],
                "allocations": item["allocations"]
            })
        if amount_paid > 0:
            conn.execute(
                """
                INSERT INTO sale_payments (
                    sale_id,
                    amount,
                    payment_mode,
                    reference_note
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    sale_id,
                    amount_paid,
                    payment_mode,
                    reference_note
                )
            )
        if due_amount > 0:
            conn.execute(
                """
                INSERT INTO udhaar (
                    customer_id,
                    sale_id,
                    entry_type,
                    amount,
                    description,
                    original_transcript,
                    language
                )
                VALUES (?, ?, 'CREDIT', ?, ?, ?, ?)
                """,
                (
                    customer_id,
                    sale_id,
                    due_amount,
                    f"Credit for sale #{sale_id}",
                    original_transcript,
                    language
                )
            )
        return {
            "sale_id": sale_id,
            "customer_id": customer_id,
            "total_items": len(bill_items),
            "total_amount": total_amount,
            "amount_paid": amount_paid,
            "due_amount": due_amount,
            "payment_status": payment_status,
            "total_cost": sum(item["cost_amount"] for item in bill_items),
            "total_profit": sum(item["total_amount"] - item["cost_amount"] for item in bill_items),
            "items": bill_items
        }

def add_sale_with_name(
    db,
    *,
    items,
    customer_id=None,
    customer_name=None,
    customer_phone=None,
    amount_paid=0,
    payment_mode=None,
    reference_note=None,
    original_transcript=None,
    language=None
):
    """
    Create a sales bill containing multiple products.

    Products are identified using name, variant_name, selling_price, and
    selling_price_unit instead of product_id.

    Uses FIFO (First In, First Out) batch allocation.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database.

    items : list of dict
        Products included in the sales bill.

        Each dictionary must contain:

        name : str
            Product name.

        variant_name : str or None
            Product variant. Defaults to None.

        quantity : float or int
            Quantity being sold. Must be greater than zero.

        quantity_unit : str
            Unit of the sold quantity.

        selling_price : float or int
            Selling price per unit. Must be non-negative.

        selling_price_unit : str
            Unit associated with the selling price.

        Example
        -------
        items = [
            {
                "name": "Rice",
                "variant_name": "Premium",
                "quantity": 5,
                "quantity_unit": "kg",
                "selling_price": 80,
                "selling_price_unit": "kg"
            }
        ]

    customer_id : int, optional
        Existing customer ID.

    customer_name : str, optional
        Customer name. An existing customer is reused; otherwise, a new customer
        is created.

    customer_phone : str, optional
        Phone number of a newly created customer.

    amount_paid : float or int, optional
        Amount received. Defaults to 0.

    payment_mode : str, optional
        CASH, UPI, CARD, or OTHER.

    reference_note : str, optional
        Payment reference or transaction note.

    original_transcript : str, optional
        Original voice transcription or input text.

    language : str, optional
        Language of the original transcript.

    Returns
    -------
    dict
        Sales bill details containing:

        sale_id : int
            Created sales transaction ID.

        customer_id : int or None
            Associated customer ID.

        total_items : int
            Number of products sold.

        total_amount : float
            Total bill amount.

        amount_paid : float
            Amount received.

        due_amount : float
            Outstanding customer credit.

        payment_status : str
            PAID, PARTIAL, or UDHAAR.

        total_cost : float
            Total FIFO purchase cost.

        total_profit : float
            Gross profit from the sale.

        items : list of dict
            Individual sale item details, including product ID, product name,
            variant, costs, profit, and FIFO batch allocations.

    Raises
    ------
    ValueError
        If product identification fails, customer is invalid, payment information
        is invalid, or stock is insufficient.

    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Products are identified using all four identifying fields.
    - Product names are matched case-insensitively.
    - NULL variants are matched using SQLite's IS operator.
    - FIFO batch allocation is used.
    - Purchase batch stock is reduced.
    - SALE stock movements are recorded.
    - Payments are stored in sale_payments.
    - Outstanding amounts are stored in udhaar.
    - The entire bill is processed transactionally.

    Examples
    --------
    >>> bill = add_sale(
    ...     "shop.db",
    ...     items=[
    ...         {
    ...             "name": "Rice",
    ...             "variant_name": "Premium",
    ...             "quantity": 5,
    ...             "quantity_unit": "kg",
    ...             "selling_price": 80,
    ...             "selling_price_unit": "kg"
    ...         }
    ...     ],
    ...     amount_paid=200,
    ...     customer_name="Rahul",
    ...     payment_mode="CASH"
    ... )

    >>> print(bill["sale_id"])
    >>> print(bill["total_profit"])
    """
    if not items:
        raise ValueError("At least one sale item is required")
    if amount_paid < 0:
        raise ValueError("Payment cannot be negative")
    if amount_paid > 0 and payment_mode not in ("CASH", "UPI", "CARD", "OTHER"):
        raise ValueError("Valid payment mode is required")
    if amount_paid == 0 and payment_mode is not None:
        raise ValueError("Payment mode must be None when unpaid")
    if customer_id is not None and customer_name is not None:
        raise ValueError("Provide customer_id or customer_name, not both")
    with get_db(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if customer_id is not None:
            customer = conn.execute("SELECT id FROM customers WHERE id = ?", (customer_id,)).fetchone()
            if not customer:
                raise ValueError("Customer not found")
        elif customer_name:
            customer = conn.execute(
                """
                SELECT id FROM customers
                WHERE name = ? COLLATE NOCASE
                """,
                (customer_name,)
            ).fetchone()
            if customer:
                customer_id = customer["id"]
            else:
                customer_id = conn.execute(
                    """
                    INSERT INTO customers (name, phone)
                    VALUES (?, ?)
                    """,
                    (customer_name, customer_phone)
                ).lastrowid
        prepared_items = []
        total_amount = 0
        for item in items:
            name = item["name"]
            variant_name = item.get("variant_name")
            quantity = item["quantity"]
            quantity_unit = item["quantity_unit"]
            selling_price = item["selling_price"]
            selling_price_unit = item["selling_price_unit"]
            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero")
            if selling_price < 0:
                raise ValueError("Selling price cannot be negative")
            product = conn.execute(
                """
                SELECT id, name, variant_name
                FROM products
                WHERE name = ? COLLATE NOCASE
                  AND variant_name IS ?
                  AND selling_price = ?
                  AND selling_price_unit = ?
                LIMIT 1
                """,
                (
                    name,
                    variant_name,
                    selling_price,
                    selling_price_unit
                )
            ).fetchone()
            if not product:
                raise ValueError(
                    f"Product not found: {name} "
                    f"(variant={variant_name}, "
                    f"price={selling_price} {selling_price_unit})"
                )
            product_id = product["id"]
            item_total = quantity * selling_price
            total_amount += item_total
            prepared_items.append({
                "product_id": product_id,
                "name": product["name"],
                "variant_name": product["variant_name"],
                "quantity": quantity,
                "quantity_unit": quantity_unit,
                "selling_price": selling_price,
                "selling_price_unit": selling_price_unit,
                "total_amount": item_total
            })
        if amount_paid > total_amount:
            raise ValueError("Payment cannot exceed bill amount")
        due_amount = total_amount - amount_paid
        if due_amount > 0 and customer_id is None:
            raise ValueError("Customer is required for unpaid or partial sales")
        if due_amount == 0:
            payment_status = "PAID"
        elif amount_paid > 0:
            payment_status = "PARTIAL"
        else:
            payment_status = "UDHAAR"
        for item in prepared_items:
            batches = conn.execute(
                """
                SELECT *
                FROM purchase_batches
                WHERE product_id = ?
                  AND quantity_unit = ?
                  AND rate_unit = ?
                  AND remaining_qty > 0
                ORDER BY created_at ASC, id ASC
                """,
                (
                    item["product_id"],
                    item["quantity_unit"],
                    item["quantity_unit"]
                )
            ).fetchall()
            available = sum(batch["remaining_qty"] for batch in batches)
            if available < item["quantity"]:
                raise ValueError(
                    f"Insufficient stock for product "
                    f"{item['name']}. "
                    f"Available: {available}, "
                    f"Requested: {item['quantity']}"
                )
            remaining = item["quantity"]
            allocations = []
            cost_amount = 0
            for batch in batches:
                if remaining <= 0:
                    break
                used = min(batch["remaining_qty"], remaining)
                batch_cost = used * batch["rate"]
                allocations.append({
                    "batch_id": batch["id"],
                    "quantity": used,
                    "cost_amount": batch_cost
                })
                cost_amount += batch_cost
                remaining -= used
            item["allocations"] = allocations
            item["cost_amount"] = cost_amount
        sale_id = conn.execute(
            """
            INSERT INTO sale_transactions (
                customer_id,
                total_amount,
                amount_paid,
                due_amount,
                payment_status,
                payment_mode,
                original_transcript,
                language
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                total_amount,
                amount_paid,
                due_amount,
                payment_status,
                payment_mode,
                original_transcript,
                language
            )
        ).lastrowid
        bill_items = []
        for item in prepared_items:
            sale_item_id = conn.execute(
                """
                INSERT INTO sale_items (
                    sale_id,
                    product_id,
                    quantity,
                    quantity_unit,
                    selling_price,
                    selling_price_unit,
                    total_amount,
                    cost_amount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sale_id,
                    item["product_id"],
                    item["quantity"],
                    item["quantity_unit"],
                    item["selling_price"],
                    item["selling_price_unit"],
                    item["total_amount"],
                    item["cost_amount"]
                )
            ).lastrowid
            for allocation in item["allocations"]:
                batch_id = allocation["batch_id"]
                used = allocation["quantity"]
                conn.execute(
                    """
                    UPDATE purchase_batches
                    SET remaining_qty = remaining_qty - ?
                    WHERE id = ?
                    """,
                    (used, batch_id)
                )
                conn.execute(
                    """
                    INSERT INTO stock_movements (
                        product_id,
                        batch_id,
                        movement_type,
                        quantity_delta,
                        reference_id,
                        notes
                    )
                    VALUES (?, ?, 'SALE', ?, ?, ?)
                    """,
                    (
                        item["product_id"],
                        batch_id,
                        -used,
                        str(sale_id),
                        f"Sale #{sale_id}"
                    )
                )
            bill_items.append({
                "sale_item_id": sale_item_id,
                "product_id": item["product_id"],
                "name": item["name"],
                "variant_name": item["variant_name"],
                "quantity": item["quantity"],
                "quantity_unit": item["quantity_unit"],
                "selling_price": item["selling_price"],
                "selling_price_unit": item["selling_price_unit"],
                "total_amount": item["total_amount"],
                "cost_amount": item["cost_amount"],
                "profit": (
                    item["total_amount"] - item["cost_amount"]
                ),
                "allocations": item["allocations"]
            })
        if amount_paid > 0:
            conn.execute(
                """
                INSERT INTO sale_payments (
                    sale_id,
                    amount,
                    payment_mode,
                    reference_note
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    sale_id,
                    amount_paid,
                    payment_mode,
                    reference_note
                )
            )
        if due_amount > 0:
            conn.execute(
                """
                INSERT INTO udhaar (
                    customer_id,
                    sale_id,
                    entry_type,
                    amount,
                    description,
                    original_transcript,
                    language
                )
                VALUES (?, ?, 'CREDIT', ?, ?, ?, ?)
                """,
                (
                    customer_id,
                    sale_id,
                    due_amount,
                    f"Credit for sale #{sale_id}",
                    original_transcript,
                    language
                )
            )
        return {
            "sale_id": sale_id,
            "customer_id": customer_id,
            "total_items": len(bill_items),
            "total_amount": total_amount,
            "amount_paid": amount_paid,
            "due_amount": due_amount,
            "payment_status": payment_status,
            "total_cost": sum(item["cost_amount"] for item in bill_items),
            "total_profit": sum(item["total_amount"] - item["cost_amount"] for item in bill_items),
            "items": bill_items
        }

def cancel_sale(
    db,
    *,
    sale_id,
    refund_amount=0,
    refund_mode=None,
    refund_reference=None,
    notes=None,
    original_transcript=None,
    language=None
):
    """
    Cancel an existing sales transaction, restore inventory, reverse customer
    credit entries, and record actual refunds.

    Cancels a previously completed sale and reverses its associated inventory
    and customer credit effects.

    The function restores sold quantities to their original purchase batches
    using the SALE records in stock_movements.

    It also:
    - Records SALE_CANCELLED stock movements.
    - Reverses original CREDIT entries in the udhaar ledger.
    - Reverses payments previously recorded against the sale in udhaar.
    - Records actual customer refunds in sale_refunds.
    - Marks the original sale transaction as CANCELLED.

    Cancellation and refund are treated as separate accounting events.

    Cancelling a sale does not automatically refund the customer. Only the actual
    amount returned is recorded as a refund.

    All operations are performed within a single database transaction to maintain
    consistency across inventory, sales, refunds, and customer credit records.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    sale_id : int
        ID of the sales transaction to cancel.

        The transaction must exist in sale_transactions and must not already have
        CANCELLED status.

    refund_amount : float or int, optional
        Actual amount of money returned to the customer.

        Must be greater than or equal to zero.

        Cannot exceed the remaining refundable amount.

        The refundable amount is calculated as:

            Total payments received - Previous refunds

        Defaults to 0.

        A zero refund means the sale is cancelled without recording any additional
        cash refund.

    refund_mode : str, optional
        Payment method used to return money to the customer.

        Supported values:

        'CASH'
            Cash refund.

        'UPI'
            UPI refund.

        'CARD'
            Card refund.

        'OTHER'
            Other refund method.

        Required when refund_amount is greater than zero.

        Must be None when refund_amount is zero.

        Defaults to None.

    refund_reference : str, optional
        External reference associated with the refund.

        Can contain:
        - UPI transaction ID.
        - Bank transaction reference.
        - Refund receipt number.
        - Other payment reference.

        Stored in sale_refunds.reference_note.

        Defaults to None.

    notes : str, optional
        Additional explanation for the cancellation and inventory
        restoration.

        Examples:
        - 'Customer returned all products'
        - 'Incorrect bill generated'
        - 'Order cancelled by customer'
        - 'Damaged goods returned'

        Stored in the SALE_CANCELLED stock movement records.

        Defaults to None.

    original_transcript : str, optional
        Original voice transcription or text associated with the cancellation
        operation.

        Stored in reversal entries created in udhaar.

        Defaults to None.

    language : str, optional
        Language of the original cancellation transcript.

        Stored in reversal entries created in udhaar.

        Defaults to None.

    Returns
    -------
    dict
        Dictionary containing the cancellation summary.

        Keys
        ----
        sale_id : int
            ID of the cancelled sales transaction.

        status : str
            Final transaction status.

            Always 'CANCELLED' when the function succeeds.

        customer_id : int or None
            ID of the customer associated with the original sale.

        total_amount : float
            Original total bill amount.

        total_received : float
            Total amount received through sale_payments.

            Calculated by summing all payment records associated with the sale.

        previous_refunds : float
            Total refunds previously recorded against the sale.

        refund_amount : float
            Actual refund recorded during this cancellation.

        refund_mode : str or None
            Payment method used for the current refund.

        remaining_refundable : float
            Remaining refundable amount after the current refund.

        restored_quantity : float
            Total quantity restored across all purchase batches.

        restored_batches : int
            Number of original SALE stock movement records processed.

        reversed_credits : float
            Total amount of original CREDIT entries reversed in the udhaar
            ledger.

        reversed_udhaar_payments : float
            Total amount of previous udhaar PAYMENT entries reversed by creating
            corresponding CREDIT entries.

    Raises
    ------
    ValueError
        If refund_amount is negative.

    ValueError
        If refund_amount is positive and refund_mode is invalid
        or missing.

    ValueError
        If refund_amount is zero but refund_mode is provided.

    ValueError
        If the specified sale does not exist.

    ValueError
        If the sale has already been cancelled.

    ValueError
        If the requested refund exceeds the remaining refundable
        amount.

    ValueError
        If the original SALE stock movements cannot be found.

    ValueError
        If an original purchase batch cannot be found.

    ValueError
        If restoring stock would exceed the original purchase
        batch quantity.

    sqlite3.Error
        If a database operation, inventory restoration, ledger
        update, refund insertion, or transaction commit fails.

        The get_db() context manager rolls back the transaction
        if an exception occurs.

    Exception
        Any other exception raised during execution is propagated
        after rolling back the transaction.

    Notes
    -----
    - Only existing completed sales can be cancelled.
    - A sale cannot be cancelled more than once.
    - The original sale transaction is retained for historical records.
    - The original sale_items records are not deleted.
    - The original sale_payments records are not deleted.
    - The original udhaar entries are not deleted.
    - Actual refunds are recorded separately in sale_refunds.
    - Cancelling a sale does not imply that money was refunded.
    - Refunds cannot exceed total received payments minus previous refunds.
    - Inventory is restored to the exact purchase batches from which
      the original sale quantities were deducted.
    - Stock restoration is based on original SALE stock movements.
    - Each restored batch receives a SALE_CANCELLED movement.
    - SALE_CANCELLED quantity_delta values are positive.
    - Original CREDIT entries are reversed using ADJUSTMENT entries.
    - Previous udhaar PAYMENT entries are reversed using CREDIT entries.
    - Historical ledger records remain intact.
    - The original sale transaction is marked CANCELLED.
    - The original total_amount, amount_paid, due_amount, and
      payment_status are not modified.
    - The cancellation does not automatically change sale_items
      or sale_payments records.
    - All database modifications are transactional.
    - BEGIN IMMEDIATE acquires a reserved write lock before reading
      and modifying records, helping prevent concurrent write conflicts.

    Examples
    --------
    Cancel a sale without issuing a refund:

    >>> result = cancel_sale(
    ...     "shop.db",
    ...     sale_id=10,
    ...     notes="Incorrect bill generated"
    ... )

    Cancel a sale and issue a cash refund:

    >>> result = cancel_sale(
    ...     "shop.db",
    ...     sale_id=10,
    ...     refund_amount=500,
    ...     refund_mode="CASH",
    ...     notes="Customer returned all products"
    ... )

    Cancel a sale and issue a UPI refund:

    >>> result = cancel_sale(
    ...     "shop.db",
    ...     sale_id=15,
    ...     refund_amount=250,
    ...     refund_mode="UPI",
    ...     refund_reference="UPI-REF-12345",
    ...     notes="Order cancelled"
    ... )

    Access cancellation details:

    >>> print(result["sale_id"])
    >>> print(result["status"])
    >>> print(result["total_amount"])
    >>> print(result["total_received"])
    >>> print(result["refund_amount"])
    >>> print(result["remaining_refundable"])

    Check inventory restoration:

    >>> print(result["restored_quantity"])
    >>> print(result["restored_batches"])

    Check customer credit reversals:

    >>> print(result["reversed_credits"])
    >>> print(result["reversed_udhaar_payments"])
    """
    if refund_amount < 0:
        raise ValueError("Refund amount cannot be negative")
    if refund_amount > 0 and refund_mode not in ("CASH", "UPI", "CARD", "OTHER"):
        raise ValueError("Valid refund mode is required")
    if refund_amount == 0 and refund_mode is not None:
        raise ValueError("Refund mode must be None when refund is zero")
    with get_db(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        sale = conn.execute(
            """
            SELECT *
            FROM sale_transactions
            WHERE id = ?
            """,
            (sale_id,)
        ).fetchone()
        if not sale:
            raise ValueError("Sale not found")
        if sale["status"] == "CANCELLED":
            raise ValueError("Sale is already cancelled")
        total_received = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM sale_payments
            WHERE sale_id = ?
            """,
            (sale_id,)
        ).fetchone()[0]
        previous_refunds = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM sale_refunds
            WHERE sale_id = ?
            """,
            (sale_id,)
        ).fetchone()[0]
        refundable = total_received - previous_refunds
        if refund_amount > refundable + 0.000001:
            raise ValueError(f"Maximum refundable amount is {refundable}")
        movements = conn.execute(
            """
            SELECT *
            FROM stock_movements
            WHERE reference_id = ?
              AND movement_type = 'SALE'
            ORDER BY id
            """,
            (str(sale_id),)
        ).fetchall()
        if not movements:
            raise ValueError("Original sale stock movements not found")
        restored_quantity = 0
        for movement in movements:
            batch = conn.execute(
                """
                SELECT *
                FROM purchase_batches
                WHERE id = ?
                  AND product_id = ?
                """,
                (
                    movement["batch_id"],
                    movement["product_id"]
                )
            ).fetchone()
            if not batch:
                raise ValueError(f"Batch {movement['batch_id']} not found")
            restore_qty = abs(movement["quantity_delta"])
            new_remaining = (batch["remaining_qty"] + restore_qty)
            if new_remaining > batch["quantity"] + 0.000001:
                raise ValueError(
                    f"Cannot restore batch {batch['id']}: "
                    "stock exceeds original quantity"
                )
            conn.execute(
                """
                UPDATE purchase_batches
                SET remaining_qty = ?
                WHERE id = ?
                """,
                (new_remaining, batch["id"])
            )
            conn.execute(
                """
                INSERT INTO stock_movements (
                    product_id,
                    batch_id,
                    movement_type,
                    quantity_delta,
                    reference_id,
                    notes
                )
                VALUES (?, ?, 'SALE_CANCELLED', ?, ?, ?)
                """,
                (
                    movement["product_id"],
                    movement["batch_id"],
                    restore_qty,
                    str(sale_id),
                    notes or f"Cancellation of sale #{sale_id}"
                )
            )
            restored_quantity += restore_qty
        reversed_credits = 0
        reversed_payments = 0
        if sale["customer_id"] is not None:
            credit_entries = conn.execute(
                """
                SELECT *
                FROM udhaar
                WHERE sale_id = ?
                  AND entry_type = 'CREDIT'
                """,
                (sale_id,)
            ).fetchall()
            for entry in credit_entries:
                conn.execute(
                    """
                    INSERT INTO udhaar (
                        customer_id,
                        sale_id,
                        entry_type,
                        amount,
                        description,
                        original_transcript,
                        language
                    )
                    VALUES (?, ?, 'ADJUSTMENT', ?, ?, ?, ?)
                    """,
                    (
                        sale["customer_id"],
                        sale_id,
                        entry["amount"],
                        f"Credit reversal for cancelled sale #{sale_id}",
                        original_transcript,
                        language
                    )
                )
                reversed_credits += entry["amount"]
            payment_entries = conn.execute(
                """
                SELECT *
                FROM udhaar
                WHERE sale_id = ?
                  AND entry_type = 'PAYMENT'
                """,
                (sale_id,)
            ).fetchall()
            for entry in payment_entries:
                conn.execute(
                    """
                    INSERT INTO udhaar (
                        customer_id,
                        sale_id,
                        entry_type,
                        amount,
                        description,
                        original_transcript,
                        language
                    )
                    VALUES (?, ?, 'CREDIT', ?, ?, ?, ?)
                    """,
                    (
                        sale["customer_id"],
                        sale_id,
                        entry["amount"],
                        f"Payment reversal for cancelled sale #{sale_id}",
                        original_transcript,
                        language
                    )
                )
                reversed_payments += entry["amount"]
        if refund_amount > 0:
            conn.execute(
                """
                INSERT INTO sale_refunds (
                    sale_id,
                    amount,
                    payment_mode,
                    reference_note
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    sale_id,
                    refund_amount,
                    refund_mode,
                    refund_reference
                )
            )
        conn.execute(
            """
            UPDATE sale_transactions
            SET status = 'CANCELLED',
                cancelled_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (sale_id,)
        )
        return {
            "sale_id": sale_id,
            "status": "CANCELLED",
            "customer_id": sale["customer_id"],
            "total_amount": sale["total_amount"],
            "total_received": total_received,
            "previous_refunds": previous_refunds,
            "refund_amount": refund_amount,
            "refund_mode": refund_mode,
            "remaining_refundable": (
                refundable - refund_amount
            ),
            "restored_quantity": restored_quantity,
            "restored_batches": len(movements),
            "reversed_credits": reversed_credits,
            "reversed_udhaar_payments": reversed_payments
        }

def cancel_sale_with_name(
    db,
    *,
    sale_id,
    refund_amount=0,
    refund_mode=None,
    refund_reference=None,
    notes=None,
    original_transcript=None,
    language=None
):
    """
    Cancel a sale using product name, variant, selling price and unit.

    Restore inventory, reverse udhaar entries and record actual refunds.

    Parameters
    ----------
    db : str or pathlib.Path
        Database file path.

    sale_id : int
        ID of the sale to cancel.

    refund_amount : float, optional
        Actual amount refunded to the customer. Defaults to 0.

    refund_mode : str, optional
        Refund method: CASH, UPI, CARD or OTHER.

        Required when refund_amount is greater than zero.

    refund_reference : str, optional
        External refund transaction reference.

    notes : str, optional
        Reason for cancellation.

    original_transcript : str, optional
        Original cancellation transcript.

    language : str, optional
        Language of the cancellation transcript.

    Returns
    -------
    dict
        Cancellation summary containing sale details, restored products, refund
        details and reversed udhaar amounts.

    Raises
    ------
    ValueError
        If the sale does not exist, is already cancelled, refund details are
        invalid, or inventory restoration fails.

    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Products are identified by name, variant_name, selling_price and
      selling_price_unit.
    - Product IDs are retained internally for database relationships.
    - Inventory is restored to the original purchase batches.
    - Original SALE movements are retained.
    - SALE_CANCELLED movements are created for restored stock.
    - Original CREDIT entries are reversed using ADJUSTMENT entries.
    - Previous udhaar PAYMENT entries are reversed using CREDIT entries.
    - Actual refunds are recorded separately in sale_refunds.
    - All operations are performed in one transaction.

    Examples
    --------
    Cancel without refund:

    >>> result = cancel_sale(
    ...     "shop.db",
    ...     sale_id=10,
    ...     notes="Incorrect bill"
    ... )

    Cancel with cash refund:

    >>> result = cancel_sale(
    ...     "shop.db",
    ...     sale_id=10,
    ...     refund_amount=500,
    ...     refund_mode="CASH",
    ...     notes="Customer returned products"
    ... )

    Cancel with UPI refund:

    >>> result = cancel_sale(
    ...     "shop.db",
    ...     sale_id=10,
    ...     refund_amount=250,
    ...     refund_mode="UPI",
    ...     refund_reference="UPI-12345"
    ... )
    """
    if refund_amount < 0:
        raise ValueError("Refund amount cannot be negative")
    if refund_amount > 0 and refund_mode not in ("CASH", "UPI", "CARD", "OTHER"):
        raise ValueError("Valid refund mode is required")
    if refund_amount == 0 and refund_mode is not None:
        raise ValueError("Refund mode must be None when refund is zero")
    with get_db(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        sale = conn.execute(
            """
            SELECT *
            FROM sale_transactions
            WHERE id = ?
            """,
            (sale_id,)
        ).fetchone()
        if not sale:
            raise ValueError("Sale not found")
        if sale["status"] == "CANCELLED":
            raise ValueError("Sale is already cancelled")
        total_received = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM sale_payments
            WHERE sale_id = ?
            """,
            (sale_id,)
        ).fetchone()[0]
        previous_refunds = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM sale_refunds
            WHERE sale_id = ?
            """,
            (sale_id,)
        ).fetchone()[0]
        refundable = total_received - previous_refunds
        if refund_amount > refundable + 0.000001:
            raise ValueError(f"Maximum refundable amount is {refundable}")
        sale_items = conn.execute(
            """
            SELECT
                si.*,
                p.name,
                p.variant_name,
                p.selling_price AS current_selling_price,
                p.selling_price_unit AS current_selling_price_unit
            FROM sale_items si
            JOIN products p ON p.id = si.product_id
            WHERE si.sale_id = ?
            ORDER BY si.id
            """,
            (sale_id,)
        ).fetchall()
        if not sale_items:
            raise ValueError("Sale items not found")
        movements = conn.execute(
            """
            SELECT
                sm.*,
                p.name,
                p.variant_name,
                p.selling_price,
                p.selling_price_unit
            FROM stock_movements sm
            JOIN products p ON p.id = sm.product_id
            WHERE sm.reference_id = ?
              AND sm.movement_type = 'SALE'
            ORDER BY sm.id
            """,
            (str(sale_id),)
        ).fetchall()
        if not movements:
            raise ValueError("Original sale stock movements not found")
        restored_quantity = 0
        restored_batches = 0
        restored_products = []
        for movement in movements:
            batch = conn.execute(
                """
                SELECT *
                FROM purchase_batches
                WHERE id = ?
                  AND product_id = ?
                """,
                (
                    movement["batch_id"],
                    movement["product_id"]
                )
            ).fetchone()
            if not batch:
                raise ValueError(f"Batch {movement['batch_id']} not found")
            restore_qty = abs(movement["quantity_delta"])
            new_remaining = batch["remaining_qty"] + restore_qty
            if new_remaining > batch["quantity"] + 0.000001:
                raise ValueError(
                    f"Cannot restore batch {batch['id']}: "
                    "stock exceeds original quantity"
                )
            conn.execute(
                """
                UPDATE purchase_batches
                SET remaining_qty = ?
                WHERE id = ?
                """,
                (new_remaining, batch["id"])
            )
            conn.execute(
                """
                INSERT INTO stock_movements (
                    product_id,
                    batch_id,
                    movement_type,
                    quantity_delta,
                    reference_id,
                    notes
                )
                VALUES (?, ?, 'SALE_CANCELLED', ?, ?, ?)
                """,
                (
                    movement["product_id"],
                    batch["id"],
                    restore_qty,
                    str(sale_id),
                    notes or f"Cancellation of sale #{sale_id}"
                )
            )
            restored_quantity += restore_qty
            restored_batches += 1
            restored_products.append({
                "product_id": movement["product_id"],
                "name": movement["name"],
                "variant_name": movement["variant_name"],
                "selling_price": movement["selling_price"],
                "selling_price_unit": movement["selling_price_unit"],
                "batch_id": batch["id"],
                "restored_quantity": restore_qty,
                "remaining_qty": new_remaining
            })
        reversed_credits = 0
        reversed_payments = 0
        if sale["customer_id"] is not None:
            credit_entries = conn.execute(
                """
                SELECT *
                FROM udhaar
                WHERE sale_id = ?
                  AND entry_type = 'CREDIT'
                """,
                (sale_id,)
            ).fetchall()
            for entry in credit_entries:
                conn.execute(
                    """
                    INSERT INTO udhaar (
                        customer_id,
                        sale_id,
                        entry_type,
                        amount,
                        description,
                        original_transcript,
                        language
                    )
                    VALUES (?, ?, 'ADJUSTMENT', ?, ?, ?, ?)
                    """,
                    (
                        sale["customer_id"],
                        sale_id,
                        entry["amount"],
                        f"Credit reversal for cancelled sale #{sale_id}",
                        original_transcript,
                        language
                    )
                )
                reversed_credits += entry["amount"]
            payment_entries = conn.execute(
                """
                SELECT *
                FROM udhaar
                WHERE sale_id = ?
                  AND entry_type = 'PAYMENT'
                """,
                (sale_id,)
            ).fetchall()
            for entry in payment_entries:
                conn.execute(
                    """
                    INSERT INTO udhaar (
                        customer_id,
                        sale_id,
                        entry_type,
                        amount,
                        description,
                        original_transcript,
                        language
                    )
                    VALUES (?, ?, 'CREDIT', ?, ?, ?, ?)
                    """,
                    (
                        sale["customer_id"],
                        sale_id,
                        entry["amount"],
                        f"Payment reversal for cancelled sale #{sale_id}",
                        original_transcript,
                        language
                    )
                )
                reversed_payments += entry["amount"]
        if refund_amount > 0:
            conn.execute(
                """
                INSERT INTO sale_refunds (
                    sale_id,
                    amount,
                    payment_mode,
                    reference_note
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    sale_id,
                    refund_amount,
                    refund_mode,
                    refund_reference
                )
            )
        conn.execute(
            """
            UPDATE sale_transactions
            SET status = 'CANCELLED',
                cancelled_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (sale_id,)
        )
        return {
            "sale_id": sale_id,
            "status": "CANCELLED",
            "customer_id": sale["customer_id"],
            "total_amount": sale["total_amount"],
            "total_received": total_received,
            "previous_refunds": previous_refunds,
            "refund_amount": refund_amount,
            "refund_mode": refund_mode,
            "remaining_refundable": refundable - refund_amount,
            "restored_quantity": restored_quantity,
            "restored_batches": restored_batches,
            "restored_products": restored_products,
            "reversed_credits": reversed_credits,
            "reversed_udhaar_payments": reversed_payments,
            "items": [
                {
                    "product_id": item["product_id"],
                    "name": item["name"],
                    "variant_name": item["variant_name"],
                    "selling_price": item["selling_price"],
                    "selling_price_unit": item["selling_price_unit"],
                    "quantity": item["quantity"],
                    "quantity_unit": item["quantity_unit"],
                    "total_amount": item["total_amount"]
                }
                for item in sale_items
            ]
        }

def add_expense(
    db,
    *,
    category,
    amount,
    description=None,
    payment_mode=None,
    original_transcript=None,
    language=None
):
    """
    Add a business expense and return the inserted expense record.

    Records an expense in the expenses table, including its category, amount,
    optional description, payment method and transcript details.

    Useful for tracking recurring and non-recurring business expenses such as
    electricity bills, water bills, shop rent, transportation, maintenance and
    other operational costs.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    category : str
        Category or name of the expense.

        Cannot be empty or contain only whitespace.

        Examples:
        - 'Electricity Bill'
        - 'Water Bill'
        - 'Shop Rent'
        - 'Transportation'
        - 'Maintenance'

        Leading and trailing whitespace is automatically removed.

    amount : float or int
        Total expense amount.

        Must be greater than zero.

    description : str, optional
        Additional details about the expense.

        Examples:
        - 'November electricity bill'
        - 'Monthly shop rent'
        - 'Water tanker payment'
        - 'Repair of shop shutter'

        Defaults to None.

    payment_mode : str, optional
        Payment method used for the expense.

        Supported values:

        'CASH'
            Cash payment.

        'UPI'
            UPI payment.

        'CARD'
            Card payment.

        'OTHER'
            Other payment method.

        None
            Payment method is not specified.

        Defaults to None.

    original_transcript : str, optional
        Original voice transcription or text associated with the expense.

        Useful when expenses are recorded through voice input.

        Defaults to None.

    language : str, optional
        Language of the original transcript.

        Defaults to None.

    Returns
    -------
    dict
        Dictionary containing the complete inserted expense record.

        Keys
        ----
        id : int
            Unique ID of the newly created expense.

        category : str
            Expense category.

        description : str or None
            Additional expense description.

        amount : float
            Recorded expense amount.

        payment_mode : str or None
            Payment method used.

        original_transcript : str or None
            Original expense transcript.

        language : str or None
            Language of the original transcript.

        created_at : str
            Timestamp when the expense was recorded.

    Raises
    ------
    ValueError
        If category is empty or contains only whitespace.

    ValueError
        If amount is zero or negative.

    ValueError
        If payment_mode is not one of None, CASH, UPI, CARD or OTHER.

    sqlite3.Error
        If inserting or retrieving the expense record fails.

        The get_db() context manager rolls back the transaction if an exception
        occurs.

    Exception
        Any other exception raised during execution is propagated
        after rolling back the transaction.

    Notes
    -----
    - Each call creates a new expense record.
    - Existing expense records are not modified.
    - Expense categories are stored as provided after trimming leading and
      trailing whitespace.
    - Payment mode is optional.
    - The expense timestamp is generated automatically by SQLite.
    - The inserted record is retrieved using its generated ID.
    - The function returns a standard Python dictionary rather than a
      sqlite3.Row object.
    - Database insertion and retrieval are handled within a single database
      connection.
    - The get_db() context manager automatically commits successful operations
      and rolls back failed operations.

    Examples
    --------
    Add an electricity bill:

    >>> expense = add_expense(
    ...     "shop.db",
    ...     category="Electricity Bill",
    ...     amount=2500,
    ...     description="November electricity bill",
    ...     payment_mode="UPI"
    ... )

    Add a water bill:

    >>> expense = add_expense(
    ...     "shop.db",
    ...     category="Water Bill",
    ...     amount=500,
    ...     payment_mode="CASH"
    ... )

    Add shop rent:

    >>> expense = add_expense(
    ...     "shop.db",
    ...     category="Shop Rent",
    ...     amount=8000,
    ...     description="Monthly shop rent"
    ... )

    Add an expense using voice transcription:

    >>> expense = add_expense(
    ...     "shop.db",
    ...     category="Transportation",
    ...     amount=300,
    ...     description="Goods transportation",
    ...     original_transcript="Paid 300 for transportation",
    ...     language="en"
    ... )

    Access returned expense details:

    >>> print(expense["id"])
    >>> print(expense["category"])
    >>> print(expense["amount"])
    >>> print(expense["payment_mode"])
    >>> print(expense["created_at"])

    Convert returned record to a formatted dictionary:

    >>> print(dict(expense))
    """
    if not category or not category.strip():
        raise ValueError("Expense category is required")
    if amount <= 0:
        raise ValueError("Expense amount must be greater than zero")
    if payment_mode not in (None, "CASH", "UPI", "CARD", "OTHER"):
        raise ValueError("Invalid payment mode")
    with get_db(db) as conn:
        cursor = conn.execute(
            """
            INSERT INTO expenses (
                category,
                description,
                amount,
                payment_mode,
                original_transcript,
                language
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                category.strip(),
                description,
                amount,
                payment_mode,
                original_transcript,
                language
            )
        )
        expense_id = cursor.lastrowid
        expense = conn.execute(
            """
            SELECT *
            FROM expenses
            WHERE id = ?
            """,
            (expense_id,)
        ).fetchone()
        return dict(expense)

def get_all_products(db):
    """
    Retrieve all products from the product catalogue.

    Fetches every product stored in the products table, including products that
    currently have no available stock.

    Products are sorted alphabetically by name without case sensitivity.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    Returns
    -------
    list of dict
        List containing all product records.

        Each dictionary contains:
        - id : int
            Unique product ID.
        - name : str
            Product name.
        - variant_name : str or None
            Product variant.
        - selling_price : float
            Current selling price.
        - selling_price_unit : str
            Unit associated with the selling price.
        - created_at : str
            Product creation timestamp.
        - updated_at : str
            Last product update timestamp.

        Returns an empty list if no products exist.

    sqlite3.Error
        If the database query fails.

    Notes
    -----
    - Includes products with zero stock.
    - Does not retrieve purchase batch information.
    - Products are ordered alphabetically by name.
    - Returns standard Python dictionaries instead of sqlite3.Row objects.

    Examples
    --------
    Retrieve all products:

    >>> products = get_all_products("shop.db")

    Display product names:

    >>> for product in products:
    ...     print(product["name"])

    Get the total number of products:

    >>> print(len(products))

    Access a product's selling price:

    >>> print(products[0]["selling_price"])
    """
    with get_db(db) as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM products
            ORDER BY name COLLATE NOCASE
            """
        ).fetchall()
        return [dict(row) for row in rows]

def get_available_products(db):
    """
    Retrieve products that currently have available stock.

    Fetches products having at least one purchase batch with remaining
    stock greater than zero.

    Calculates the total available quantity across all purchase batches
    belonging to each product.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    Returns
    -------
    list of dict
        List containing available product records.

        Each dictionary contains all products table columns,
        along with:

        total_remaining_qty : float
            Sum of remaining quantities across all purchase batches belonging
            to the product.

        Returns an empty list if no products have available stock.

    sqlite3.Error
        If the database query fails.

    Notes
    -----
    - Products with zero available stock are excluded.
    - Products without purchase batches are excluded.
    - Stock is calculated by summing remaining_qty across batches.
    - Each product appears only once.
    - Results are grouped by product ID.
    - Products are sorted alphabetically by name.
    - Returns standard Python dictionaries.

    Examples
    --------
    Retrieve available products:

    >>> products = get_available_products("shop.db")

    Display available products:

    >>> for product in products:
    ...     print(
    ...         product["name"],
    ...         product["total_remaining_qty"]
    ...     )

    Get the number of available products:

    >>> print(len(products))

    Access available stock:

    >>> print(products[0]["total_remaining_qty"])
    """
    with get_db(db) as conn:
        rows = conn.execute(
            """
            SELECT
                p.*,
                SUM(pb.remaining_qty) AS total_remaining_qty
            FROM products p
            JOIN purchase_batches pb
                ON pb.product_id = p.id
            WHERE pb.remaining_qty > 0
            GROUP BY p.id
            HAVING SUM(pb.remaining_qty) > 0
            ORDER BY p.name COLLATE NOCASE
            """
        ).fetchall()
        return [dict(row) for row in rows]

def get_purchase_history(db, product_id=None):
    """
    Retrieve purchase history with associated product information.

    Fetches purchase batch records along with their corresponding product names,
    variants and selling prices.

    Can retrieve purchase history for all products or restrict results to a
    specific product ID.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    product_id : int, optional
        ID of the product whose purchase history is required.

        If provided, only purchase batches belonging to that product are returned.

        If None, purchase history for all products is returned.

        Defaults to None.

    Returns
    -------
    list of dict
        List containing purchase batch records joined with product information.

        Each dictionary contains all purchase_batches columns,
        along with:

        product_name : str
            Name of the purchased product.

        product_variant : str or None
            Variant of the purchased product.

        selling_price : float
            Current selling price of the product.

        selling_price_unit : str
            Unit associated with the selling price.

        Returns an empty list if no matching purchase records exist.

    sqlite3.Error
        If the database query fails.

    Notes
    -----
    - Retrieves historical purchase batches.
    - Includes both fully consumed and partially available batches.
    - Does not modify inventory.
    - Product information is retrieved using an SQL JOIN.
    - Results are sorted by purchase creation timestamp in descending order, with
      newer batches appearing first.
    - When product_id is None, all purchase records are returned.
    - Selling price represents the current product selling price, not necessarily
      the price at the time of purchase.
    - Returns standard Python dictionaries.

    Examples
    --------
    Retrieve purchase history for all products:

    >>> history = get_purchase_history("shop.db")

    Retrieve purchase history for a specific product:

    >>> history = get_purchase_history(
    ...     "shop.db",
    ...     product_id=1
    ... )

    Display purchase records:

    >>> for purchase in history:
    ...     print(
    ...         purchase["product_name"],
    ...         purchase["quantity"],
    ...         purchase["rate"],
    ...         purchase["total_amount"]
    ...     )

    Check remaining stock of a batch:

    >>> print(history[0]["remaining_qty"])

    Check product variant:

    >>> print(history[0]["product_variant"])
    """
    with get_db(db) as conn:
        query = """
            SELECT
                pb.*,
                p.name AS product_name,
                p.variant_name AS product_variant,
                p.selling_price,
                p.selling_price_unit
            FROM purchase_batches pb
            JOIN products p
                ON p.id = pb.product_id
        """
        if product_id is not None:
            query += " WHERE pb.product_id = ?"
        query += " ORDER BY pb.created_at DESC, pb.id DESC"
        if product_id is not None:
            return [dict(row) for row in conn.execute(query, (product_id,)).fetchall()]
        return [dict(row) for row in conn.execute(query).fetchall()]

def get_purchase_history_by_name(db, name):
    """
    Retrieve purchase history of a product using its name.

    Fetches all purchase batches belonging to products with the specified name,
    including all their variants.

    Product name matching is case-insensitive.

    This function is useful when a product has multiple variants and purchase
    history needs to be viewed collectively.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    name : str
        Name of the product whose purchase history is required.

        Matching is performed using case-insensitive comparison.

        Examples:
        - 'Milk'
        - 'Rice'
        - 'Sugar'
        - 'Cooking Oil'

    Returns
    -------
    list of dict
        List containing purchase batch records for all matching product variants.

        Each dictionary contains all purchase_batches columns, along with:

        product_name : str
            Name of the purchased product.

        product_variant : str or None
            Variant of the purchased product.

        selling_price : float
            Current selling price of the product.

        selling_price_unit : str
            Unit associated with the selling price.

        Returns an empty list if no matching purchase records exist.

    sqlite3.Error
        If the database query fails.

    Notes
    -----
    - Product name matching is case-insensitive.
    - Retrieves purchase history for every matching variant.
    - Does not require a product ID.
    - Includes fully consumed and partially available batches.
    - Results are grouped in display order by product variant.
    - Within each variant, newer purchase batches appear first.
    - Selling price represents the current product selling price.
    - Does not modify inventory.
    - Returns standard Python dictionaries.

    Examples
    --------
    Retrieve purchase history by product name:

    >>> history = get_purchase_history_by_name(
    ...     "shop.db",
    ...     "Milk"
    ... )

    Display all variants:

    >>> for purchase in history:
    ...     print(
    ...         purchase["product_name"],
    ...         purchase["product_variant"]
    ...     )

    Display purchase quantities and rates:

    >>> for purchase in history:
    ...     print(
    ...         purchase["quantity"],
    ...         purchase["quantity_unit"],
    ...         purchase["rate"],
    ...         purchase["rate_unit"],
    ...         purchase["total_amount"]
    ...     )

    Display remaining stock:

    >>> for purchase in history:
    ...     print(
    ...         purchase["product_variant"],
    ...         purchase["remaining_qty"]
    ...     )
    """
    with get_db(db) as conn:
        rows = conn.execute(
            """
            SELECT
                pb.*,
                p.name AS product_name,
                p.variant_name AS product_variant,
                p.selling_price,
                p.selling_price_unit
            FROM purchase_batches pb
            JOIN products p
                ON p.id = pb.product_id
            WHERE p.name = ? COLLATE NOCASE
            ORDER BY
                p.variant_name COLLATE NOCASE,
                pb.created_at DESC,
                pb.id DESC
            """,
            (name,)
        ).fetchall()
        return [dict(row) for row in rows]

def get_stock_movements(
    db,
    product_id=None,
    batch_id=None,
    movement_type=None,
    reference_id=None
):
    """
    Retrieve stock movement history with associated product and purchase batch
    details.

    Supports optional filtering by product, purchase batch, movement type, and
    reference ID.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    product_id : int, optional
        ID of the product whose stock movement history is required.

        If None, movements for all products are returned.

    batch_id : int, optional
        ID of a specific purchase batch.

        If provided, only movements associated with that batch are returned.

    movement_type : str, optional
        Type of stock movement to filter.

        Supported values:

        - 'OPENING_STOCK'
        - 'PURCHASE'
        - 'SALE'
        - 'SALE_RETURN'
        - 'DAMAGE'
        - 'STOCK_ADJUSTMENT'
        - 'SALE_CANCELLED'

        If None, all movement types are included.

    reference_id : str, optional
        External transaction or reference ID associated with the movement.

        Can be used to retrieve movements belonging to a particular sale,
        purchase, adjustment, or other transaction.

        If None, no reference-based filtering is applied.

    Returns
    -------
    list of dict
        List of stock movement records ordered by newest first.

        Each dictionary contains the following fields:

        id : int
            Unique stock movement ID.

        product_id : int
            Associated product ID.

        batch_id : int
            Associated purchase batch ID.

        movement_type : str
            Type of stock movement.

        quantity_delta : float
            Signed quantity change.

            Negative values indicate stock deduction.
            Positive values indicate stock addition.

        reference_id : str or None
            Associated external transaction reference.

        notes : str or None
            Additional movement description.

        created_at : str
            Timestamp when the movement was recorded.

        product_name : str
            Name of the associated product.

        product_variant : str or None
            Product variant name.

        batch_quantity : float
            Original quantity purchased in the batch.

        quantity_unit : str
            Unit of the purchased quantity.

        purchase_rate : float
            Purchase rate of the batch.

        rate_unit : str
            Unit associated with the purchase rate.

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Product and purchase batch details are retrieved using SQL JOINs.
    - Multiple filters can be applied simultaneously.
    - Only movements having valid associated products and batches are returned.
    - Results are ordered by created_at DESC and id DESC.
    - The function does not modify stock or movement records.
    - Returns an empty list if no matching records exist.

    Examples
    --------
    Retrieve all stock movements:

    >>> movements = get_stock_movements("shop.db")

    Retrieve movements for a specific product:

    >>> movements = get_stock_movements(
    ...     "shop.db",
    ...     product_id=1
    ... )

    Retrieve damaged stock movements:

    >>> movements = get_stock_movements(
    ...     "shop.db",
    ...     movement_type="DAMAGE"
    ... )

    Retrieve movements for a specific batch:

    >>> movements = get_stock_movements(
    ...     "shop.db",
    ...     batch_id=5
    ... )

    Retrieve all stock movements associated with a sale:

    >>> movements = get_stock_movements(
    ...     "shop.db",
    ...     reference_id="12"
    ... )

    Combine multiple filters:

    >>> movements = get_stock_movements(
    ...     "shop.db",
    ...     product_id=1,
    ...     movement_type="SALE"
    ... )
    """
    with get_db(db) as conn:
        query = """
            SELECT
                sm.*,
                p.name AS product_name,
                p.variant_name AS product_variant,
                pb.quantity AS batch_quantity,
                pb.quantity_unit,
                pb.rate AS purchase_rate,
                pb.rate_unit
            FROM stock_movements sm
            JOIN products p
                ON p.id = sm.product_id
            JOIN purchase_batches pb
                ON pb.id = sm.batch_id
            WHERE 1 = 1
        """
        params = []
        if product_id is not None:
            query += " AND sm.product_id = ?"
            params.append(product_id)
        if batch_id is not None:
            query += " AND sm.batch_id = ?"
            params.append(batch_id)
        if movement_type is not None:
            query += " AND sm.movement_type = ?"
            params.append(movement_type)
        if reference_id is not None:
            query += " AND sm.reference_id = ?"
            params.append(reference_id)
        query += " ORDER BY sm.created_at DESC, sm.id DESC"
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

def get_stock_movement_summary(db, product_id=None):
    """
    Generate a stock movement summary grouped by movement type.

    Calculates the total number of movements and net quantity change for each
    movement type.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    product_id : int, optional
        ID of the product whose movement summary is required.

        If None, the summary includes movements for all products.

    Returns
    -------
    list of dict
        List of movement summary records.

        Each dictionary contains:

        movement_type : str
            Type of stock movement.

        movement_count : int
            Total number of movements recorded for that type.

        net_quantity : float
            Sum of quantity_delta for that movement type.

            Positive values indicate net stock additions.
            Negative values indicate net stock deductions.

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Results are grouped by movement_type.
    - Net quantity is calculated using SUM(quantity_delta).
    - An optional product_id filter restricts the summary to one product.
    - Results are ordered alphabetically by movement_type.
    - The function does not modify stock or movement records.
    - Returns an empty list if no matching movements exist.
    - Net quantity represents historical movement totals, not necessarily
      the current available stock.

    Examples
    --------
    Get movement summary for all products:

    >>> summary = get_stock_movement_summary("shop.db")

    Get movement summary for a specific product:

    >>> summary = get_stock_movement_summary(
    ...     "shop.db",
    ...     product_id=1
    ... )

    Display movement summary:

    >>> for movement in summary:
    ...     print(
    ...         movement["movement_type"],
    ...         movement["movement_count"],
    ...         movement["net_quantity"]
    ...     )
    """
    with get_db(db) as conn:
        query = """
            SELECT
                sm.movement_type,
                COUNT(*) AS movement_count,
                SUM(sm.quantity_delta) AS net_quantity
            FROM stock_movements sm
        """
        params = []
        if product_id is not None:
            query += " WHERE sm.product_id = ?"
            params.append(product_id)
        query += """
            GROUP BY sm.movement_type
            ORDER BY sm.movement_type
        """
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

def get_sale_details(db, sale_id):
    """
    Retrieve complete details of a sale transaction, including customer
    information, purchased items, payment history, udhaar entries, and
    calculated financial summaries.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    sale_id : int
        Unique ID of the sale transaction.

        The sale must exist in sale_transactions.

    Returns
    -------
    dict or None
        Returns None if the specified sale does not exist.

        Otherwise, returns a dictionary containing the following sections:

        sale : dict
            Main sale transaction details.

            Includes:

            id : int
                Sale transaction ID.

            customer_id : int or None
                Associated customer ID.

            customer_name : str or None
                Customer name.

            customer_phone : str or None
                Customer phone number.

            total_amount : float
                Total bill amount.

            amount_paid : float
                Amount paid at the time of sale.

            due_amount : float
                Outstanding amount.

            payment_status : str
                Payment status: PAID, PARTIAL, or UDHAAR.

            payment_mode : str or None
                Initial payment mode.

            status : str
                Sale status: COMPLETED or CANCELLED.

            created_at : str
                Sale creation timestamp.

            updated_at : str
                Last update timestamp.

            cancelled_at : str or None
                Cancellation timestamp, if applicable.

        items : list of dict
            List of products included in the sale.

            Each dictionary contains:

            sale item ID, product ID, product name, product variant,
            quantity, quantity unit, selling price, selling price unit,
            total amount, cost amount, and creation timestamp.

        payments : list of dict
            List of payment records associated with the sale.

            Each dictionary contains payment ID, sale ID, amount,
            payment mode, reference note, and creation timestamp.

        udhaar : list of dict
            List of customer credit ledger entries associated with the sale.

            Includes CREDIT, PAYMENT, and ADJUSTMENT records.

        summary : dict
            Calculated financial summary.

            total_items : int
                Number of sale item records.

            total_quantity : float
                Sum of quantities across all sale items.

            total_amount : float
                Total sale amount.

            total_cost : float
                Total purchase cost of sold products.

            total_profit : float
                Gross profit calculated as total_amount minus total_cost.

            amount_paid : float
                Amount recorded as paid in the sale transaction.

            payment_records_total : float
                Sum of individual payment records.

            due_amount : float
                Outstanding amount.

            payment_status : str
                Payment status of the transaction.

            status : str
                Current sale status.

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Customer information is retrieved using a LEFT JOIN.
    - Sale item details are retrieved using products.
    - Payment history is retrieved from sale_payments.
    - Customer credit history is retrieved from udhaar.
    - Total cost is calculated using the cost_amount stored in sale_items.
    - Total profit is calculated as total sales amount minus total cost.
    - Payment records are returned in chronological order.
    - Udhaar entries are returned in chronological order.
    - The function supports both completed and cancelled sales.
    - The function does not modify any database records.
    - Historical selling prices and costs are taken from sale_items rather
      than the current product catalogue.

    Examples
    --------
    Retrieve a complete sale:

    >>> bill = get_sale_details("shop.db", sale_id=1)

    Check whether the sale exists:

    >>> if bill:
    ...     print(bill["sale"]["customer_name"])
    ...     print(bill["summary"]["total_amount"])
    ...     print(bill["summary"]["total_profit"])

    Display purchased items:

    >>> for item in bill["items"]:
    ...     print(
    ...         item["product_name"],
    ...         item["product_variant"],
    ...         item["quantity"],
    ...         item["total_amount"]
    ...     )

    Display payment history:

    >>> for payment in bill["payments"]:
    ...     print(
    ...         payment["amount"],
    ...         payment["payment_mode"]
    ...     )

    Display udhaar history:

    >>> for entry in bill["udhaar"]:
    ...     print(
    ...         entry["entry_type"],
    ...         entry["amount"],
    ...         entry["description"]
    ...     )

    Display complete financial summary:

    >>> summary = bill["summary"]

    >>> print("Total:", summary["total_amount"])
    >>> print("Paid:", summary["amount_paid"])
    >>> print("Due:", summary["due_amount"])
    >>> print("Profit:", summary["total_profit"])
    """
    with get_db(db) as conn:
        sale = conn.execute(
            """
            SELECT
                st.*,
                c.name AS customer_name,
                c.phone AS customer_phone
            FROM sale_transactions st
            LEFT JOIN customers c
                ON c.id = st.customer_id
            WHERE st.id = ?
            """,
            (sale_id,)
        ).fetchone()
        if not sale:
            return None
        sale = dict(sale)
        items = conn.execute(
            """
            SELECT
                si.*,
                p.name AS product_name,
                p.variant_name AS product_variant
            FROM sale_items si
            JOIN products p
                ON p.id = si.product_id
            WHERE si.sale_id = ?
            ORDER BY si.id
            """,
            (sale_id,)
        ).fetchall()
        items = [dict(row) for row in items]
        payments = conn.execute(
            """
            SELECT *
            FROM sale_payments
            WHERE sale_id = ?
            ORDER BY created_at, id
            """,
            (sale_id,)
        ).fetchall()
        payments = [dict(row) for row in payments]
        udhaar_entries = conn.execute(
            """
            SELECT *
            FROM udhaar
            WHERE sale_id = ?
            ORDER BY created_at, id
            """,
            (sale_id,)
        ).fetchall()
        udhaar_entries = [dict(row) for row in udhaar_entries]
        total_cost = sum(item["cost_amount"] for item in items)
        total_profit = sum(item["total_amount"] - item["cost_amount"] for item in items)
        total_paid = sum(payment["amount"] for payment in payments)
        return {
            "sale": sale,
            "items": items,
            "payments": payments,
            "udhaar": udhaar_entries,
            "summary": {
                "total_items": len(items),
                "total_quantity": sum(item["quantity"] for item in items),
                "total_amount": sale["total_amount"],
                "total_cost": total_cost,
                "total_profit": total_profit,
                "amount_paid": sale["amount_paid"],
                "payment_records_total": total_paid,
                "due_amount": sale["due_amount"],
                "payment_status": sale["payment_status"],
                "status": sale["status"]
            }
        }

def get_all_customers(db):
    """
    Retrieve all registered customers along with their purchase statistics
    and current outstanding udhaar balance.

    Calculates the total number of transactions, completed purchase amount,
    total amount paid, and outstanding customer credit balance.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    Returns
    -------
    list of dict
        List of customer records ordered alphabetically by customer name.

        Each dictionary contains:

        id : int
            Unique customer ID.

        name : str
            Customer name.

        phone : str or None
            Customer phone number.

        created_at : str
            Customer registration timestamp.

        updated_at : str
            Last customer update timestamp.

        total_transactions : int
            Total number of sale transactions associated with the customer,
            including cancelled transactions.

        total_purchases : float
            Total value of completed sales.

            Cancelled sales are excluded.

        total_paid : float
            Total amount_paid recorded against completed sales.

        udhaar : float
            Current outstanding customer credit balance.

            Calculated as:

            CREDIT - PAYMENT - ADJUSTMENT

            Positive values indicate outstanding dues.
            Zero indicates no outstanding balance.
            Negative values indicate an excess payment or credit balance.

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Uses LEFT JOIN to include customers who have never made a purchase.
    - Cancelled transactions are excluded from purchase and payment totals.
    - All udhaar ledger entries are considered when calculating outstanding
      balances.
    - Customers are ordered alphabetically without case sensitivity.
    - Returns an empty list if no customers exist.
    - Does not modify database records.

    Examples
    --------
    Retrieve all customers:

    >>> customers = get_all_customers("shop.db")

    Display customer information:

    >>> for customer in customers:
    ...     print(
    ...         customer["name"],
    ...         customer["total_purchases"],
    ...         customer["total_paid"],
    ...         customer["udhaar"]
    ...     )

    Get the number of registered customers:

    >>> print(len(customers))
    """
    with get_db(db) as conn:
        rows = conn.execute(
            """
            SELECT
                c.*,

                COUNT(DISTINCT st.id) AS total_transactions,

                COALESCE(SUM(
                    CASE
                        WHEN st.status = 'COMPLETED'
                        THEN st.total_amount
                        ELSE 0
                    END
                ), 0) AS total_purchases,

                COALESCE(SUM(
                    CASE
                        WHEN st.status = 'COMPLETED'
                        THEN st.amount_paid
                        ELSE 0
                    END
                ), 0) AS total_paid,

                COALESCE((
                    SELECT SUM(
                        CASE
                            WHEN u.entry_type = 'CREDIT'
                                THEN u.amount
                            WHEN u.entry_type IN ('PAYMENT', 'ADJUSTMENT')
                                THEN -u.amount
                        END
                    )
                    FROM udhaar u
                    WHERE u.customer_id = c.id
                ), 0) AS udhaar

            FROM customers c

            LEFT JOIN sale_transactions st
                ON st.customer_id = c.id

            GROUP BY c.id

            ORDER BY c.name COLLATE NOCASE
            """
        ).fetchall()
        return [dict(row) for row in rows]

def get_customers_with_udhaar(db):
    """
    Retrieve customers having an outstanding udhaar balance greater
    than the specified internal tolerance.

    Uses get_all_customers() to retrieve customer information and filters
    customers whose outstanding balance is positive.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    Returns
    -------
    list of dict
        List of customer dictionaries having an outstanding udhaar balance
        greater than 0.001.

        Each dictionary contains all fields returned by get_all_customers():

        id : int
            Unique customer ID.

        name : str
            Customer name.

        phone : str or None
            Customer phone number.

        total_transactions : int
            Total number of sale transactions.

        total_purchases : float
            Total value of completed purchases.

        total_paid : float
            Total amount paid against completed sales.

        udhaar : float
            Current outstanding credit balance.

    Raises
    ------
    sqlite3.Error
        If a database operation fails while retrieving customer records.

    Notes
    -----
    - Only customers with udhaar greater than 0.001 are returned.
    - Customers with zero or negative balances are excluded.
    - The function does not independently calculate udhaar.
    - Customer statistics are inherited from get_all_customers().
    - Results retain the alphabetical ordering of get_all_customers().
    - Returns an empty list if no customers have outstanding dues.

    Examples
    --------
    Retrieve all customers with outstanding udhaar:

    >>> customers = get_customers_with_udhaar("shop.db")

    Display customer dues:

    >>> for customer in customers:
    ...     print(
    ...         customer["name"],
    ...         customer["phone"],
    ...         customer["udhaar"]
    ...     )

    Calculate total outstanding udhaar:

    >>> total_udhaar = sum(
    ...     customer["udhaar"]
    ...     for customer in customers
    ... )

    >>> print(total_udhaar)
    """
    customers = get_all_customers(db)
    return [customer for customer in customers if customer["udhaar"] > 0.001]

def get_customer_purchase_history(
    db,
    *,
    customer_id=None,
    customer_name=None
):
    """
    Retrieve complete purchase history and financial details for a customer.

    Returns customer information, all associated sale transactions,
    purchased products, payment records, udhaar ledger entries, and
    calculated overall customer statistics.

    Supports identifying customers using either their unique customer ID
    or their name.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    customer_id : int, optional
        Unique ID of the customer whose purchase history is required.

        If provided, customer_name must be None.

    customer_name : str, optional
        Name of the customer whose purchase history is required.

        Matching is case-insensitive.

        If provided, customer_id must be None.

    Returns
    -------
    dict or None
        Returns None if the specified customer does not exist.

        Otherwise, returns a dictionary containing:

        customer : dict
            Customer registration details.

            Includes:

            id : int
                Unique customer ID.

            name : str
                Customer name.

            phone : str or None
                Customer phone number.

            created_at : str
                Customer registration timestamp.

            updated_at : str
                Last customer update timestamp.

        total_transactions : int
            Total number of sale transactions associated with the customer,
            including cancelled transactions.

        total_purchases : float
            Total value of completed sales.

            Cancelled sales are excluded.

        total_paid : float
            Total amount paid across completed sales.

        udhaar : float
            Current outstanding customer credit balance.

            Calculated from the complete udhaar ledger:

            CREDIT - PAYMENT - ADJUSTMENT

        transactions : list of dict
            List of all customer sale transactions, ordered newest first.

            Each transaction dictionary contains:

            sale : dict
                Complete sale transaction details.

                Includes sale ID, customer ID, total amount, amount paid,
                due amount, payment status, payment mode, transaction status,
                creation timestamp, and cancellation timestamp.

            items : list of dict
                Products purchased in the transaction.

                Each item includes:

                - sale item ID
                - product ID
                - product name
                - product variant
                - quantity
                - quantity unit
                - selling price
                - selling price unit
                - total amount
                - cost amount
                - creation timestamp

            payments : list of dict
                Payment records associated with the sale.

                Includes payment ID, amount, payment mode, reference note,
                and creation timestamp.

            udhaar : list of dict
                Credit ledger entries associated with the sale.

                Includes CREDIT, PAYMENT, and ADJUSTMENT records.

    Raises
    ------
    ValueError
        If neither customer_id nor customer_name is provided.

    ValueError
        If both customer_id and customer_name are provided.

    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Exactly one customer identifier must be provided.
    - Customer name matching is case-insensitive.
    - All sale transactions are included, including cancelled sales.
    - Transactions are ordered by created_at DESC and id DESC.
    - Sale items are retrieved using JOINs with the products table.
    - Payment history is retrieved from sale_payments.
    - Credit history is retrieved from udhaar.
    - Customer udhaar is calculated using all ledger entries, not only
      entries belonging to individual sales.
    - Cancelled sales are excluded from total_purchases and total_paid.
    - The function does not modify database records.
    - Returns None when no matching customer exists.

    Examples
    --------
    Retrieve history using customer ID:

    >>> history = get_customer_purchase_history(
    ...     "shop.db",
    ...     customer_id=1
    ... )

    Retrieve history using customer name:

    >>> history = get_customer_purchase_history(
    ...     "shop.db",
    ...     customer_name="Rahul"
    ... )

    Display customer details:

    >>> if history:
    ...     print(history["customer"]["name"])
    ...     print(history["customer"]["phone"])

    Display financial summary:

    >>> if history:
    ...     print("Transactions:", history["total_transactions"])
    ...     print("Purchases:", history["total_purchases"])
    ...     print("Total Paid:", history["total_paid"])
    ...     print("Outstanding Udhaar:", history["udhaar"])

    Display complete purchase history:

    >>> for transaction in history["transactions"]:
    ...     sale = transaction["sale"]
    ...
    ...     print("Bill:", sale["id"])
    ...     print("Date:", sale["created_at"])
    ...     print("Total:", sale["total_amount"])
    ...     print("Due:", sale["due_amount"])
    ...     print("Status:", sale["status"])
    ...
    ...     for item in transaction["items"]:
    ...         print(
    ...             item["product_name"],
    ...             item["product_variant"],
    ...             item["quantity"],
    ...             item["total_amount"]
    ...         )

    Display customer payment history:

    >>> for transaction in history["transactions"]:
    ...     for payment in transaction["payments"]:
    ...         print(
    ...             payment["amount"],
    ...             payment["payment_mode"],
    ...             payment["created_at"]
    ...         )

    Display customer udhaar ledger:

    >>> for transaction in history["transactions"]:
    ...     for entry in transaction["udhaar"]:
    ...         print(
    ...             entry["entry_type"],
    ...             entry["amount"],
    ...             entry["description"]
    ...         )
    """
    if customer_id is None and customer_name is None:
        raise ValueError("Provide customer_id or customer_name")
    if customer_id is not None and customer_name is not None:
        raise ValueError("Provide only one customer identifier")
    with get_db(db) as conn:
        if customer_id is not None:
            customer = conn.execute(
                """
                SELECT *
                FROM customers
                WHERE id = ?
                """,
                (customer_id,)
            ).fetchone()
        else:
            customer = conn.execute(
                """
                SELECT *
                FROM customers
                WHERE name = ? COLLATE NOCASE
                """,
                (customer_name,)
            ).fetchone()
        if not customer:
            return None
        customer = dict(customer)
        sales = conn.execute(
            """
            SELECT *
            FROM sale_transactions
            WHERE customer_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (customer["id"],)
        ).fetchall()
        transactions = []
        for sale in sales:
            sale = dict(sale)
            items = conn.execute(
                """
                SELECT
                    si.*,
                    p.name AS product_name,
                    p.variant_name AS product_variant
                FROM sale_items si
                JOIN products p
                    ON p.id = si.product_id
                WHERE si.sale_id = ?
                ORDER BY si.id
                """,
                (sale["id"],)
            ).fetchall()
            payments = conn.execute(
                """
                SELECT *
                FROM sale_payments
                WHERE sale_id = ?
                ORDER BY created_at, id
                """,
                (sale["id"],)
            ).fetchall()
            udhaar_entries = conn.execute(
                """
                SELECT *
                FROM udhaar
                WHERE sale_id = ?
                ORDER BY created_at, id
                """,
                (sale["id"],)
            ).fetchall()
            transactions.append({
                "sale": sale,
                "items": [dict(row) for row in items],
                "payments": [dict(row) for row in payments],
                "udhaar": [dict(row) for row in udhaar_entries]
            })
        balance = conn.execute(
            """
            SELECT COALESCE(
                SUM(
                    CASE
                        WHEN entry_type = 'CREDIT'
                            THEN amount
                        WHEN entry_type IN ('PAYMENT', 'ADJUSTMENT')
                            THEN -amount
                    END
                ), 0
            ) AS balance
            FROM udhaar
            WHERE customer_id = ?
            """,
            (customer["id"],)
        ).fetchone()["balance"]
        completed_sales = [t["sale"] for t in transactions if t["sale"]["status"] == "COMPLETED"]
        return {
            "customer": customer,
            "total_transactions": len(transactions),
            "total_purchases": sum(sale["total_amount"] for sale in completed_sales),
            "total_paid": sum(sale["amount_paid"] for sale in completed_sales),
            "udhaar": balance,
            "transactions": transactions
        }

def get_expenses(
    db,
    *,
    category=None,
    start_date=None,
    end_date=None
):
    """
    Retrieve business expense records with optional filtering by category
    and date range.

    Supports retrieving all expenses, expenses belonging to a particular
    category, or expenses recorded within a specified date range.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    category : str, optional
        Expense category to filter.

        Matching is case-insensitive.

        Examples:
            'Electricity'
            'Water Bill'
            'Rent'
            'Transportation'
            'Maintenance'

        If None, expenses from all categories are returned.

    start_date : str, optional
        Starting date for expense retrieval.

        Must use YYYY-MM-DD format.

        The specified date is inclusive.

        If None, no lower date boundary is applied.

    end_date : str, optional
        Ending date for expense retrieval.

        Must use YYYY-MM-DD format.

        The specified date is inclusive.

        If None, no upper date boundary is applied.

    Returns
    -------
    list of dict
        List of expense records ordered by newest first.

        Each dictionary contains:

        id : int
            Unique expense ID.

        category : str
            Expense category.

        description : str or None
            Additional expense description.

        amount : float
            Expense amount.

        payment_mode : str or None
            Payment method.

            Possible values:
                CASH, UPI, CARD, OTHER, None.

        original_transcript : str or None
            Original voice or text input associated with the expense.

        language : str or None
            Language of the original input.

        created_at : str
            Expense creation timestamp.

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Category matching is case-insensitive.
    - start_date is inclusive.
    - end_date is inclusive, including all expenses recorded on that day.
    - Both date filters can be applied simultaneously.
    - Results are ordered by created_at DESC and id DESC.
    - Returns an empty list if no matching expenses exist.
    - Does not modify database records.

    Examples
    --------
    Retrieve all expenses:

    >>> expenses = get_expenses("shop.db")

    Retrieve electricity expenses:

    >>> expenses = get_expenses(
    ...     "shop.db",
    ...     category="Electricity"
    ... )

    Retrieve expenses for a date range:

    >>> expenses = get_expenses(
    ...     "shop.db",
    ...     start_date="2026-11-01",
    ...     end_date="2026-11-29"
    ... )

    Retrieve water bills for a particular month:

    >>> expenses = get_expenses(
    ...     "shop.db",
    ...     category="Water Bill",
    ...     start_date="2026-11-01",
    ...     end_date="2026-11-30"
    ... )

    Calculate total expenses:

    >>> total = sum(
    ...     expense["amount"]
    ...     for expense in expenses
    ... )

    >>> print(total)
    """
    query = """
        SELECT *
        FROM expenses
        WHERE 1 = 1
    """
    params = []
    if category:
        query += " AND category = ? COLLATE NOCASE"
        params.append(category)
    if start_date:
        query += " AND created_at >= ?"
        params.append(start_date)
    if end_date:
        query += " AND created_at < datetime(?, '+1 day')"
        params.append(end_date)
    query += " ORDER BY created_at DESC, id DESC"
    with get_db(db) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

def get_expense_summary(
    db,
    *,
    start_date=None,
    end_date=None
):
    """
    Generate an expense summary grouped by category.

    Calculates the number of expense records and total expenditure
    for each category within an optional date range.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    start_date : str, optional
        Starting date for expense aggregation.

        Must use YYYY-MM-DD format.

        The specified date is inclusive.

        If None, no lower date boundary is applied.

    end_date : str, optional
        Ending date for expense aggregation.

        Must use YYYY-MM-DD format.

        The specified date is inclusive.

        If None, no upper date boundary is applied.

    Returns
    -------
    dict
        Dictionary containing expense summaries.

        categories : list of dict
            List of expense summaries grouped by category.

            Each dictionary contains:

            category : str
                Expense category.

            total_entries : int
                Number of expense records belonging to that category.

            total_amount : float
                Combined expenditure for that category.

        total_expenses : float
            Combined expenditure across all returned categories.

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Expenses are grouped by category without case sensitivity.
    - start_date is inclusive.
    - end_date is inclusive.
    - Both date filters can be applied simultaneously.
    - Categories are ordered by total_amount DESC.
    - total_expenses is calculated by summing the category totals.
    - Returns zero total expenses and an empty categories list if no
      matching expense records exist.
    - Does not modify database records.

    Examples
    --------
    Retrieve the complete expense summary:

    >>> summary = get_expense_summary("shop.db")

    Display category-wise expenses:

    >>> for category in summary["categories"]:
    ...     print(
    ...         category["category"],
    ...         category["total_entries"],
    ...         category["total_amount"]
    ...     )

    Display total expenses:

    >>> print(summary["total_expenses"])

    Retrieve monthly expense summary:

    >>> summary = get_expense_summary(
    ...     "shop.db",
    ...     start_date="2026-11-01",
    ...     end_date="2026-11-30"
    ... )
    """
    query = """
        SELECT
            category,
            COUNT(*) AS total_entries,
            SUM(amount) AS total_amount
        FROM expenses
        WHERE 1 = 1
    """
    params = []
    if start_date:
        query += " AND created_at >= ?"
        params.append(start_date)
    if end_date:
        query += " AND created_at < datetime(?, '+1 day')"
        params.append(end_date)
    query += """
        GROUP BY category COLLATE NOCASE
        ORDER BY total_amount DESC
    """
    with get_db(db) as conn:
        rows = conn.execute(query, params).fetchall()
        result = [dict(row) for row in rows]
        return {
            "categories": result,
            "total_expenses": sum(row["total_amount"] for row in result)
        }

def get_daily_metrics(db, date=None):
    """
    Calculate daily financial and business performance metrics.

    Retrieves purchase expenditure, operating expenses, completed sales,
    payment collections, outstanding dues, cost of goods sold, gross profit,
    and net profit for a specified date.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    date : str, optional
        Date for which business metrics should be calculated.

        Must use YYYY-MM-DD format.

        If None, defaults to the current UTC date using SQLite date('now').

    Returns
    -------
    dict
        Dictionary containing daily business metrics.

        date : str
            Date for which metrics were calculated.

        purchases : float
            Total purchase expenditure recorded on the specified date.

            Calculated using the sum of purchase_batches.total_amount.

        expenses : float
            Total business expenses recorded on the specified date.

            Calculated using the sum of expenses.amount.

        sales : float
            Total value of completed sales recorded on the specified date.

        total_received : float
            Total amount_paid recorded against completed sales.

        total_due : float
            Total outstanding dues generated by completed sales.

        cost_of_goods_sold : float
            Total purchase cost of products sold on the specified date.

            Calculated using sale_items.cost_amount.

        gross_profit : float
            Gross profit generated from completed sales.

            Calculated as:

            Sales - Cost of Goods Sold

        net_profit : float
            Net profit after deducting recorded business expenses.

            Calculated as:

            Gross Profit - Expenses

    Raises
    ------
    sqlite3.Error
        If a database operation fails.

    Notes
    -----
    - Only COMPLETED sales are included in sales and profit calculations.
    - Cancelled sales are excluded.
    - Purchases are calculated using purchase_batches.total_amount.
    - Expenses are calculated using expenses.amount.
    - Gross profit is calculated using the historical cost_amount stored
      in sale_items.
    - Net profit deducts operating expenses from gross profit.
    - Purchase expenditure is reported separately and is not directly
      subtracted from net profit because the cost of sold inventory is
      already accounted for through cost_of_goods_sold.
    - Payment collections are based on sale_transactions.amount_paid.
    - Outstanding dues are based on sale_transactions.due_amount.
    - All date comparisons use SQLite timestamps and UTC date boundaries.
    - The function does not modify database records.

    Examples
    --------
    Calculate today's business metrics:

    >>> metrics = get_daily_metrics("shop.db")

    Calculate metrics for a specific date:

    >>> metrics = get_daily_metrics(
    ...     "shop.db",
    ...     date="2026-11-29"
    ... )

    Display financial metrics:

    >>> print("Date:", metrics["date"])
    >>> print("Purchases:", metrics["purchases"])
    >>> print("Expenses:", metrics["expenses"])
    >>> print("Sales:", metrics["sales"])
    >>> print("Received:", metrics["total_received"])
    >>> print("Due:", metrics["total_due"])
    >>> print("Cost of Goods Sold:", metrics["cost_of_goods_sold"])
    >>> print("Gross Profit:", metrics["gross_profit"])
    >>> print("Net Profit:", metrics["net_profit"])
    """
    with get_db(db) as conn:
        if date is None:
            date = conn.execute("SELECT date('now')").fetchone()[0]
        purchases = conn.execute(
            """
            SELECT COALESCE(SUM(total_amount), 0)
            FROM purchase_batches
            WHERE date(created_at) = ?
            """,
            (date,)
        ).fetchone()[0]
        expenses = conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM expenses
            WHERE date(created_at) = ?
            """,
            (date,)
        ).fetchone()[0]
        sales = conn.execute(
            """
            SELECT
                COALESCE(SUM(total_amount), 0) AS total_sales,
                COALESCE(SUM(amount_paid), 0) AS total_received,
                COALESCE(SUM(due_amount), 0) AS total_due
            FROM sale_transactions
            WHERE date(created_at) = ?
              AND status = 'COMPLETED'
            """,
            (date,)
        ).fetchone()
        profit = conn.execute(
            """
            SELECT
                COALESCE(SUM(si.cost_amount), 0) AS total_cost,
                COALESCE(
                    SUM(si.total_amount - si.cost_amount), 0
                ) AS gross_profit
            FROM sale_items si
            JOIN sale_transactions st
                ON st.id = si.sale_id
            WHERE date(st.created_at) = ?
              AND st.status = 'COMPLETED'
            """,
            (date,)
        ).fetchone()
        gross_profit = profit["gross_profit"]
        net_profit = gross_profit - expenses
        return {
            "date": date,
            "purchases": purchases,
            "expenses": expenses,
            "sales": sales["total_sales"],
            "total_received": sales["total_received"],
            "total_due": sales["total_due"],
            "cost_of_goods_sold": profit["total_cost"],
            "gross_profit": gross_profit,
            "net_profit": net_profit
        }

def get_customers_with_udhaar_above(db, amount=2000):
    """
    Retrieve customers whose outstanding udhaar exceeds a specified amount.

    Fetches all customers using get_all_customers() and filters the results
    to include only customers whose outstanding udhaar balance is greater
    than the specified threshold.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    amount : float or int, optional
        Minimum outstanding udhaar threshold.

        Only customers with an outstanding balance strictly greater
        than this amount are returned.

        Defaults to 2000.

    Returns
    -------
    list of dict
        List of customers whose outstanding udhaar exceeds the specified
        amount.

        Each dictionary contains customer details and calculated metrics,
        including:

        id : int
            Customer ID.

        name : str
            Customer name.

        phone : str or None
            Customer phone number.

        total_transactions : int
            Total number of sale transactions.

        total_purchases : float
            Total value of completed purchases.

        total_paid : float
            Total amount paid across completed sales.

        udhaar : float
            Current outstanding customer balance.

    Notes
    -----
    - Uses get_all_customers() to retrieve customer information.
    - Customers with udhaar equal to the threshold are excluded.
    - Customers with zero or negative outstanding balances are excluded
      when the threshold is zero or greater.
    - The function does not modify the database.

    Examples
    --------
    Retrieve customers with udhaar greater than 2000:

    >>> customers = get_customers_with_udhaar_above("shop.db")

    Retrieve customers with udhaar greater than 5000:

    >>> customers = get_customers_with_udhaar_above(
    ...     "shop.db",
    ...     amount=5000
    ... )

    Display customer names and outstanding balances:

    >>> for customer in customers:
    ...     print(customer["name"], customer["udhaar"])
    """
    customers = get_all_customers(db)
    return [customer for customer in customers if customer["udhaar"] > amount]

def predict_restock(
    db,
    *,
    lookback_days=7,
    target_days=14,
    low_stock_days=7
):
    """
    Predict product restocking requirements using recent stock movements.

    Calculates average daily product demand using completed sales and
    sales returns over a configurable historical period.

    Estimates how many days the current stock will last and recommends
    purchase quantities to maintain the desired number of stock days.

    Only products whose estimated remaining stock duration is less than
    or equal to the specified low-stock threshold are returned.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    lookback_days : int, optional
        Number of previous days used to calculate average daily demand.

        Sales and sales returns within this period are considered.

        Must be greater than zero.

        Defaults to 7.

    target_days : int, optional
        Number of days of inventory to maintain.

        The recommended restocking quantity is calculated using the
        average daily demand multiplied by this value.

        Must be greater than zero.

        Defaults to 14.

    low_stock_days : int or float, optional
        Maximum estimated remaining stock duration for a product to
        qualify for restocking recommendations.

        Products whose estimated stock duration exceeds this threshold
        are excluded.

        Must be greater than or equal to zero.

        Defaults to 7.

    Returns
    -------
    list of dict
        List of products requiring restocking, sorted by urgency.

        Each dictionary contains:

        product_id : int
            Unique product ID.

        name : str
            Product name.

        variant_name : str or None
            Product variant.

        selling_price : float
            Current selling price.

        selling_price_unit : str
            Selling price unit.

        current_stock : float
            Total remaining stock across all purchase batches.

        weekly_sales : float
            Net quantity sold during the lookback period, after
            accounting for sales returns.

        daily_sales : float
            Average daily demand.

        days_remaining : float
            Estimated number of days until stock depletion.

        target_stock : int
            Recommended stock quantity for the target period.

        restock_quantity : int
            Recommended additional purchase quantity.

        shortage : int
            Quantity required to reach the target stock level.

        urgency : str
            Restocking urgency classification.

            Possible values:

            'OUT OF STOCK'
                No stock remains.

            'CRITICAL'
                Estimated stock duration is two days or less.

            'LOW'
                Stock duration exceeds two days but is within the
                configured low_stock_days threshold.

    Raises
    ------
    ValueError
        If lookback_days or target_days is less than or equal to zero.

    ValueError
        If low_stock_days is negative.

    sqlite3.Error
        If a database query fails.

    Notes
    -----
    - Uses stock_movements to calculate sales demand.
    - Only SALE and SALE_RETURN movements are considered.
    - SALE movements increase calculated demand.
    - SALE_RETURN movements decrease calculated demand.
    - Only movements associated with COMPLETED sales are considered.
    - Current stock is calculated by summing remaining_qty across
      all purchase batches belonging to a product.
    - Products without recorded sales during the lookback period
      are excluded.
    - Restocking quantity is rounded up to the next whole unit.
    - Recommendations are sorted by remaining stock duration,
      with faster-selling products receiving higher priority.
    - The function does not create purchase batches or modify inventory.
    - Predictions assume recent demand remains reasonably consistent.

    Examples
    --------
    Predict restocking requirements using the default settings:

    >>> recommendations = predict_restock("shop.db")

    Use the previous 7 days of sales and maintain 14 days of stock:

    >>> recommendations = predict_restock(
    ...     "shop.db",
    ...     lookback_days=7,
    ...     target_days=14,
    ...     low_stock_days=7
    ... )

    Use a 30-day sales history:

    >>> recommendations = predict_restock(
    ...     "shop.db",
    ...     lookback_days=30,
    ...     target_days=15,
    ...     low_stock_days=5
    ... )

    Display restocking recommendations:

    >>> for product in recommendations:
    ...     print(
    ...         product["name"],
    ...         product["days_remaining"],
    ...         product["restock_quantity"],
    ...         product["urgency"]
    ...     )
    """
    if lookback_days <= 0 or target_days <= 0:
        raise ValueError("Days must be greater than zero")
    if low_stock_days < 0:
        raise ValueError("low_stock_days cannot be negative")
    with get_db(db) as conn:
        rows = conn.execute(
            """
            WITH current_stock AS (
                SELECT
                    product_id,
                    SUM(remaining_qty) AS stock
                FROM purchase_batches
                GROUP BY product_id
            ),

            weekly_sales AS (
                SELECT
                    sm.product_id,

                    SUM(
                        CASE
                            WHEN sm.movement_type = 'SALE'
                                THEN ABS(sm.quantity_delta)

                            WHEN sm.movement_type = 'SALE_RETURN'
                                THEN -ABS(sm.quantity_delta)

                            ELSE 0
                        END
                    ) AS sold_quantity

                FROM stock_movements sm

                JOIN sale_transactions st
                    ON st.id = CAST(sm.reference_id AS INTEGER)

                WHERE sm.movement_type IN (
                    'SALE',
                    'SALE_RETURN'
                )
                AND st.status = 'COMPLETED'
                AND st.created_at >= datetime(
                    'now', ?
                )

                GROUP BY sm.product_id
            )

            SELECT
                p.id AS product_id,
                p.name,
                p.variant_name,
                p.selling_price,
                p.selling_price_unit,

                COALESCE(cs.stock, 0) AS current_stock,

                COALESCE(ws.sold_quantity, 0) AS weekly_sales

            FROM products p

            LEFT JOIN current_stock cs
                ON cs.product_id = p.id

            LEFT JOIN weekly_sales ws
                ON ws.product_id = p.id

            WHERE COALESCE(ws.sold_quantity, 0) > 0

            ORDER BY p.name COLLATE NOCASE
            """,
            (f"-{lookback_days} days",)
        ).fetchall()
        recommendations = []
        for row in rows:
            row = dict(row)
            stock = row["current_stock"]
            sold = max(0, row["weekly_sales"])
            daily_sales = sold / lookback_days
            days_remaining = (stock / daily_sales if daily_sales > 0 else float("inf"))
            target_stock = daily_sales * target_days
            restock_quantity = max(0, math.ceil(target_stock - stock))
            if days_remaining > low_stock_days:
                continue
            row.update({
                "daily_sales": round(daily_sales, 2),
                "days_remaining": round(days_remaining, 1),
                "target_stock": math.ceil(target_stock),
                "restock_quantity": restock_quantity,
                "shortage": max(0, math.ceil(target_stock - stock)),
                "urgency": (
                    "OUT OF STOCK" if stock <= 0
                    else "CRITICAL" if days_remaining <= 2
                    else "LOW"
                )
            })
            recommendations.append(row)
        recommendations.sort(key=lambda x: (x["days_remaining"], -x["daily_sales"]))
        return recommendations

def get_old_stock(db, months=6):
    """
    Retrieve old purchase batches that still have remaining stock.

    Identifies purchase batches that were purchased at least the specified
    number of months ago and still contain available inventory.

    Also calculates the estimated remaining stock value and age of
    each purchase batch.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database file.

    months : int, optional
        Minimum age of purchase batches, expressed in months.

        Only batches purchased on or before the calculated cutoff date
        are returned.

        Must be greater than zero.

        Defaults to 6.

    Returns
    -------
    list of dict
        List of old purchase batches containing remaining stock.

        Each dictionary contains:

        batch_id : int
            Unique purchase batch ID.

        product_id : int
            ID of the associated product.

        name : str
            Product name.

        variant_name : str or None
            Product variant.

        quantity : float
            Originally purchased quantity.

        quantity_unit : str
            Unit of the purchased quantity.

        remaining_qty : float
            Quantity still available in the batch.

        rate : float
            Original purchase rate.

        rate_unit : str
            Unit associated with the purchase rate.

        total_amount : float
            Original purchase amount.

        remaining_stock_value : float
            Estimated purchase value of remaining stock.

        purchase_date : str
            Original purchase batch creation timestamp.

        age_days : int
            Number of days elapsed since the purchase batch was created.

    Raises
    ------
    ValueError
        If months is less than or equal to zero.

    sqlite3.Error
        If a database query fails.

    Notes
    -----
    - Uses purchase_batches and products tables.
    - Only batches with remaining_qty greater than zero are returned.
    - Batches are filtered using their original created_at timestamp.
    - The cutoff date is calculated relative to the current SQLite date
      and time.
    - Remaining stock value is calculated as:

          remaining_qty * rate

    - Results are ordered by purchase date in ascending order.
    - Older purchase batches appear first.
    - The function does not modify inventory or purchase records.
    - Remaining stock value represents estimated purchase cost,
      not current selling value.

    Examples
    --------
    Retrieve batches older than six months:

    >>> old_stock = get_old_stock("shop.db")

    Retrieve batches older than three months:

    >>> old_stock = get_old_stock(
    ...     "shop.db",
    ...     months=3
    ... )

    Display old inventory:

    >>> for batch in old_stock:
    ...     print(
    ...         batch["name"],
    ...         batch["variant_name"],
    ...         batch["remaining_qty"],
    ...         batch["remaining_stock_value"],
    ...         batch["age_days"]
    ...     )

    Calculate the total value of old remaining stock:

    >>> total_value = sum(
    ...     batch["remaining_stock_value"]
    ...     for batch in old_stock
    ... )

    >>> print(total_value)
    """
    if months <= 0:
        raise ValueError("Months must be greater than zero")
    with get_db(db) as conn:
        rows = conn.execute(
            """
            SELECT
                pb.id AS batch_id,
                pb.product_id,
                p.name,
                p.variant_name,

                pb.quantity,
                pb.quantity_unit,
                pb.remaining_qty,

                pb.rate,
                pb.rate_unit,

                pb.total_amount,

                ROUND(
                    pb.remaining_qty * pb.rate,
                    2
                ) AS remaining_stock_value,

                pb.created_at AS purchase_date,

                CAST(
                    julianday('now') -
                    julianday(pb.created_at)
                    AS INTEGER
                ) AS age_days

            FROM purchase_batches pb

            JOIN products p
                ON p.id = pb.product_id

            WHERE pb.remaining_qty > 0

              AND pb.created_at <= datetime(
                  'now',
                  ?
              )

            ORDER BY pb.created_at ASC
            """,
            (f"-{months} months",)
        ).fetchall()
        return [dict(row) for row in rows]

def display(data, name=None):
    """
    Display a list of dictionaries as a formatted console table.

    Automatically determines column names from the dictionary keys
    and adjusts column widths according to the longest value in
    each column.

    Supports displaying different database query results without
    requiring a separate formatting function for each table.

    Parameters
    ----------
    data : list of dict
        List of dictionaries containing records to display.

        Each dictionary represents one row.

        Dictionary keys are used as column headers, and dictionary
        values are displayed as corresponding cell values.

        All dictionaries should have consistent keys.

    name : str, optional
        Optional heading displayed above the table.

        Defaults to None.

    Returns
    -------
    None
        Prints the formatted table to the console.

    Notes
    -----
    - Displays a message if the supplied data is empty or None.
    - Prints the optional heading even when no records are available.
    - Column names are taken from the first dictionary.
    - Column widths are automatically calculated.
    - None values are displayed as '-'.
    - All values are converted to strings before printing.
    - Columns are left-aligned.
    - The function does not modify the supplied data or database.

    Examples
    --------
    Display all products:

    >>> products = get_all_products("shop.db")
    >>> display(products)

    Display available products with a heading:

    >>> products = get_available_products("shop.db")
    >>> display(products, name="AVAILABLE PRODUCTS")

    Display purchase history:

    >>> history = get_purchase_history("shop.db")
    >>> display(history, name="PURCHASE HISTORY")

    Display customer records:

    >>> customers = get_all_customers("shop.db")
    >>> display(customers, name="CUSTOMER REPORT")

    Display an empty result:

    >>> display([], name="NO RECORDS")
    """
    if not data:
        if name:
            print(f"{name}")
        print("No records found.")
        return
    if name:
        print(f"{name}")
    columns = list(data[0].keys())
    rows = [[str(row.get(col)) if row.get(col) is not None else "-" for col in columns] for row in data]
    widths = [max(len(str(col)), max(len(row[i]) for row in rows)) for i, col in enumerate(columns)]
    separator = "-+-".join("-" * width for width in widths)
    header = " | ".join(str(col).ljust(widths[i]) for i, col in enumerate(columns))
    print(header)
    print(separator)
    for row in rows:
        print(" | ".join(value.ljust(widths[i]) for i, value in enumerate(row)))

def print_bill(bill):
    """
    Print a formatted sales bill with customer and payment information.

    Displays the bill number, transaction date, customer details,
    purchased products, quantities, selling prices, item totals,
    payment summary, payment status, and transaction status.

    Also displays the payment history associated with the sale.

    Parameters
    ----------
    bill : dict or None
        Complete bill dictionary returned by get_sale_details().

        The dictionary must contain:

        sale : dict
            Sale transaction information.

            Required keys:

            id : int
                Sale transaction ID.

            created_at : str
                Transaction creation timestamp.

            customer_name : str or None
                Customer name. Displays 'Walk-in' if unavailable.

            customer_phone : str or None
                Customer phone number.

        items : list of dict
            Purchased products included in the bill.

            Required keys:

            product_name : str
                Product name.

            product_variant : str or None
                Product variant.

            quantity : float
                Purchased quantity.

            selling_price : float
                Selling price per unit.

            total_amount : float
                Total amount for the item.

        payments : list of dict
            Payment records associated with the sale.

            Required keys:

            created_at : str
                Payment timestamp.

            payment_mode : str
                Payment method.

            amount : float
                Payment amount.

        summary : dict
            Calculated bill summary.

            Required keys:

            total_amount : float
                Total bill amount.

            amount_paid : float
                Total amount paid.

            due_amount : float
                Outstanding amount.

            payment_status : str
                Payment status: PAID, PARTIAL, or UDHAAR.

            status : str
                Transaction status: COMPLETED or CANCELLED.

    Returns
    -------
    None
        Prints the formatted sales bill to the console.

    Notes
    -----
    - Displays a message if the supplied bill is None or empty.
    - Product variants are displayed alongside product names.
    - Product names are truncated to 20 characters.
    - Walk-in is displayed when no customer name is available.
    - Payment history is displayed only when payment records exist.
    - Amounts are displayed to two decimal places.
    - The function does not modify the database.
    - This function prints a bill representation; it does not
      generate a PDF or send the bill to a printer.

    Examples
    --------
    Print a bill using its sale ID:

    >>> bill = get_sale_details("shop.db", sale_id=1)
    >>> print_bill(bill)

    Print a bill after creating a sale:

    >>> result = add_sale(
    ...     "shop.db",
    ...     items=[...],
    ...     amount_paid=500,
    ...     payment_mode="CASH"
    ... )
    >>> bill = get_sale_details(
    ...     "shop.db",
    ...     sale_id=result["sale_id"]
    ... )
    >>> print_bill(bill)
    """
    if not bill:
        print("Bill not found")
        return
    sale = bill["sale"]
    summary = bill["summary"]
    print("=" * 55)
    print("                    SALES BILL")
    print("=" * 55)
    print(f"Bill No      : {sale['id']}")
    print(f"Date         : {sale['created_at']}")
    print(f"Customer     : {sale['customer_name'] or 'Walk-in'}")
    print(f"Phone        : {sale['customer_phone'] or '-'}")
    print("-" * 55)
    print(
        f"{'Product':20} {'Qty':>8} "
        f"{'Rate':>10} {'Amount':>12}"
    )
    print("-" * 55)
    for item in bill["items"]:
        product_name = item["product_name"]
        if item["product_variant"]:
            product_name += f" ({item['product_variant']})"
        print(
            f"{product_name[:20]:20} "
            f"{item['quantity']:>8g} "
            f"{item['selling_price']:>10.2f} "
            f"{item['total_amount']:>12.2f}"
        )
    print("-" * 55)
    print(f"Total Amount : {summary['total_amount']:.2f}")
    print(f"Total Paid   : {summary['amount_paid']:.2f}")
    print(f"Balance Due  : {summary['due_amount']:.2f}")
    print(f"Payment      : {summary['payment_status']}")
    print(f"Status       : {summary['status']}")
    print("-" * 55)
    if bill["payments"]:
        print("PAYMENT HISTORY")
        for payment in bill["payments"]:
            print(
                f"{payment['created_at']} | "
                f"{payment['payment_mode']} | "
                f"{payment['amount']:.2f}"
            )
    print("=" * 55)
    print("                 THANK YOU!")
    print("=" * 55)

def display_daily_metrics(metrics):
    """
    Display a formatted daily business performance report.

    Prints daily purchases, expenses, sales, cost of goods sold,
    gross profit, net profit, amount received, and outstanding
    customer udhaar.

    Parameters
    ----------
    metrics : dict
        Dictionary containing daily business metrics returned by
        get_daily_metrics().

        Required keys:

        date : str
            Report date in YYYY-MM-DD format.

        purchases : float
            Total purchase amount recorded on the specified date.

        expenses : float
            Total business expenses recorded on the specified date.

        sales : float
            Total completed sales amount.

        cost_of_goods_sold : float
            Total purchase cost of products sold.

        gross_profit : float
            Gross profit calculated as:

                sales - cost_of_goods_sold

        net_profit : float
            Net profit calculated as:

                gross_profit - expenses

        total_received : float
            Total amount received from completed sales.

        total_due : float
            Outstanding amount from completed sales.

    Returns
    -------
    None
        Prints the formatted daily business report to the console.

    Notes
    -----
    - Displays a message if no metrics are available.
    - All monetary values are displayed in Indian Rupees (₹).
    - Monetary values are formatted to two decimal places.
    - Purchases represent purchase batch amounts recorded on the date.
    - Sales include only completed transactions.
    - Amount received and outstanding udhaar are displayed separately.
    - Net profit excludes other income and financial adjustments
      not included in get_daily_metrics().
    - The function does not modify the database.

    Examples
    --------
    Display today's business report:

    >>> metrics = get_daily_metrics("shop.db")
    >>> display_daily_metrics(metrics)

    Display a report for a specific date:

    >>> metrics = get_daily_metrics(
    ...     "shop.db",
    ...     date="2026-11-29"
    ... )
    >>> display_daily_metrics(metrics)

    Display an empty report:

    >>> display_daily_metrics(None)
    """
    if not metrics:
        print("No metrics available")
        return
    print("=" * 40)
    print("          DAILY BUSINESS REPORT")
    print("=" * 40)
    print(f"Date                  : {metrics['date']}")
    print("-" * 40)
    print(f"Purchases             : ₹{metrics['purchases']:,.2f}")
    print(f"Expenses              : ₹{metrics['expenses']:,.2f}")
    print(f"Total Sales           : ₹{metrics['sales']:,.2f}")
    print("-" * 40)
    print(
        f"Cost of Goods Sold    : "
        f"₹{metrics['cost_of_goods_sold']:,.2f}"
    )
    print(f"Gross Profit          : ₹{metrics['gross_profit']:,.2f}")
    print(f"Net Profit            : ₹{metrics['net_profit']:,.2f}")
    print("-" * 40)
    print(f"Amount Received       : ₹{metrics['total_received']:,.2f}")
    print(f"Outstanding Udhaar    : ₹{metrics['total_due']:,.2f}")
    print("=" * 40)

def display_restock(recommendations):
    """
    Display a formatted report of predicted product restocking requirements.

    Prints current inventory, recent sales, average daily demand,
    estimated remaining stock duration, recommended purchase quantity,
    and urgency classification for each product.

    Parameters
    ----------
    recommendations : list of dict
        List of restocking recommendations returned by predict_restock().

        Each dictionary must contain:

        name : str
            Product name.

        variant_name : str or None
            Product variant.

        current_stock : float
            Total available stock across purchase batches.

        weekly_sales : float
            Net quantity sold during the lookback period.

        daily_sales : float
            Average daily sales quantity.

        days_remaining : float
            Estimated number of days before stock depletion.

        restock_quantity : int
            Recommended additional purchase quantity.

        urgency : str
            Restocking priority.

            Possible values:

            'OUT OF STOCK'
                No stock remains.

            'CRITICAL'
                Estimated stock duration is two days or less.

            'LOW'
                Stock requires replenishment within the configured
                low-stock threshold.

    Returns
    -------
    None
        Prints the formatted restocking report to the console.

    Notes
    -----
    - Displays a message if no products require restocking.
    - Product variants are displayed alongside product names.
    - Product names are truncated to 20 characters.
    - Stock and sales quantities are displayed with two decimal places.
    - Remaining stock duration is displayed with one decimal place.
    - Recommendations are displayed in the order provided by
      predict_restock().
    - The function does not modify inventory or database records.

    Examples
    --------
    Generate and display restocking recommendations:

    >>> recommendations = predict_restock("shop.db")
    >>> display_restock(recommendations)

    Use a 30-day sales history:

    >>> recommendations = predict_restock(
    ...     "shop.db",
    ...     lookback_days=30,
    ...     target_days=15
    ... )
    >>> display_restock(recommendations)

    Display an empty report:

    >>> display_restock([])
    """
    if not recommendations:
        print("\nNo products currently require restocking.")
        return
    print("=" * 95)
    print("                 WEEKLY RESTOCK PREDICTION")
    print("=" * 95)
    print(
        f"{'Product':20} "
        f"{'Stock':>9} "
        f"{'Weekly':>9} "
        f"{'Daily':>8} "
        f"{'Days Left':>10} "
        f"{'Restock':>9} "
        f"{'Status':>14}"
    )
    print("-" * 95)
    for item in recommendations:
        name = item["name"]
        if item["variant_name"]:
            name += f" ({item['variant_name']})"
        print(
            f"{name[:20]:20} "
            f"{item['current_stock']:>9.2f} "
            f"{item['weekly_sales']:>9.2f} "
            f"{item['daily_sales']:>8.2f} "
            f"{item['days_remaining']:>10.1f} "
            f"{item['restock_quantity']:>9} "
            f"{item['urgency']:>14}"
        )
    print("=" * 95)
    total_products = len(recommendations)
    print(f"Products requiring restock: {total_products}")

def display_old_stock(items):
    """
    Display a formatted report of old purchase batches with remaining stock.

    Prints product names, variants, batch IDs, purchase dates, original
    quantities, remaining quantities, stock age, and estimated remaining
    inventory value in a tabular format.

    Also calculates and displays the combined value of all old stock.

    Parameters
    ----------
    items : list of dict
        List of old stock records returned by get_old_stock().

        Each dictionary must contain:

        name : str
            Product name.

        variant_name : str or None
            Product variant.

        batch_id : int
            Purchase batch ID.

        purchase_date : str
            Original purchase timestamp.

        quantity : float
            Originally purchased quantity.

        remaining_qty : float
            Remaining quantity in the batch.

        age_days : int
            Age of the purchase batch in days.

        remaining_stock_value : float
            Estimated purchase value of remaining stock.

    Returns
    -------
    None
        Prints the formatted old stock report to the console.

    Notes
    -----
    - Displays a message if no old stock records are available.
    - Product variants are displayed alongside product names.
    - Product names are truncated to 20 characters.
    - Remaining stock value is calculated by get_old_stock().
    - The total remaining stock value is calculated by summing
      remaining_stock_value across all supplied records.
    - Currency values are displayed in Indian Rupees (₹).
    - The function does not modify the database.

    Examples
    --------
    Display stock older than six months:

    >>> old_stock = get_old_stock("shop.db")
    >>> display_old_stock(old_stock)

    Display stock older than three months:

    >>> old_stock = get_old_stock("shop.db", months=3)
    >>> display_old_stock(old_stock)

    Display an empty report:

    >>> display_old_stock([])
    """
    if not items:
        print("\nNo old stock found.")
        return
    print("=" * 100)
    print("                    OLD STOCK REPORT")
    print("=" * 100)
    print(
        f"{'Product':20} "
        f"{'Batch':>7} "
        f"{'Purchased':>12} "
        f"{'Original':>10} "
        f"{'Remaining':>10} "
        f"{'Age(days)':>10} "
        f"{'Value':>12}"
    )
    print("-" * 100)
    total_value = 0
    for item in items:
        name = item["name"]
        if item["variant_name"]:
            name += f" ({item['variant_name']})"
        total_value += item["remaining_stock_value"]
        print(
            f"{name[:20]:20} "
            f"{item['batch_id']:>7} "
            f"{item['purchase_date'][:10]:>12} "
            f"{item['quantity']:>10.2f} "
            f"{item['remaining_qty']:>10.2f} "
            f"{item['age_days']:>10} "
            f"{item['remaining_stock_value']:>12.2f}"
        )
    print("-" * 100)
    print(f"Total old stock value: ₹{total_value:,.2f}")
    print("=" * 100)

def export_database_json(db, output_file):
    """
    Export all database tables and their records to a JSON file.

    Parameters
    ----------
    db : str or pathlib.Path
        Path to the SQLite database.

    output_file : str or pathlib.Path
        Destination JSON file path.

    Returns
    -------
    dict
        Export summary containing table names and record counts.
    """
    with get_db(db) as conn:
        tables = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()
        data = {
            "format": "sqlite_json_backup",
            "version": 1,
            "tables": {}
        }
        summary = {}
        for table in tables:
            table_name = table["name"]
            rows = conn.execute(f'SELECT * FROM "{table_name}"').fetchall()
            records = [dict(row) for row in rows]
            data["tables"][table_name] = records
            summary[table_name] = len(records)
    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)
    return {
        "file": str(output_file),
        "tables_exported": len(summary),
        "records_exported": summary,
        "total_records": sum(summary.values())
    }

def import_database_json(db, input_file):
    """
    Import database records from a JSON backup.

    Existing records are skipped based on their primary keys.
    Existing data is never overwritten.

    Parameters
    ----------
    db : str or pathlib.Path
        Destination SQLite database.

    input_file : str or pathlib.Path
        JSON backup file.

    Returns
    -------
    dict
        Import summary showing inserted and skipped records.
    """
    try:
        with open(input_file, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Backup file not found: {input_file}")
    if data.get("format") != "sqlite_json_backup":
        raise ValueError("Invalid database backup format")
    tables_data = data.get("tables", {})
    inserted = {}
    skipped = {}
    missing_tables = []
    with get_db(db) as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("PRAGMA foreign_keys = ON")
        foreign_key_order = [
            "products",
            "customers",
            "purchase_batches",
            "sale_transactions",
            "sale_items",
            "sale_payments",
            "udhaar",
            "sale_refunds",
            "stock_movements",
            "expenses"
        ]
        import_order = foreign_key_order + [table for table in tables_data if table not in foreign_key_order]
        for table_name in import_order:
            records = tables_data.get(table_name, [])
            if not records:
                continue
            table_exists = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name = ?
                """,
                (table_name,)
            ).fetchone()
            if not table_exists:
                missing_tables.append(table_name)
                continue
            columns_info = conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
            primary_keys = [column["name"] for column in columns_info if column["pk"]]
            if not primary_keys:
                raise ValueError(f"Table {table_name} has no primary key")
            inserted[table_name] = 0
            skipped[table_name] = 0
            for record in records:
                columns = list(record.keys())
                where_clause = " AND ".join(f'"{key}" = ?' for key in primary_keys)
                primary_values = [record[key] for key in primary_keys]
                existing = conn.execute(
                    f"""
                    SELECT 1
                    FROM "{table_name}"
                    WHERE {where_clause}
                    LIMIT 1
                    """,
                    primary_values
                ).fetchone()
                if existing:
                    skipped[table_name] += 1
                    continue
                column_names = ", ".join(f'"{column}"' for column in columns)
                placeholders = ", ".join("?" for _ in columns)
                values = [record[column] for column in columns]
                conn.execute(
                    f"""
                    INSERT INTO "{table_name}" (
                        {column_names}
                    )
                    VALUES ({placeholders})
                    """,
                    values
                )
                inserted[table_name] += 1
    return {
        "file": str(input_file),
        "records_inserted": inserted,
        "records_skipped": skipped,
        "missing_tables": missing_tables,
        "total_inserted": sum(inserted.values()),
        "total_skipped": sum(skipped.values())
    }