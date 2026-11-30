import sqlite3
from datetime import date, timedelta

from Book import Book


class Library:
    def __init__(self, database_name="library.db"):
        self.database_name = database_name
        self.books = []
        self.borrow_history = []
        self.purchase_history = []
        self.last_return_fine = 0.0

        self.connection = sqlite3.connect(self.database_name)
        self._create_tables()
        self._seed_database_if_needed()
        self._seed_extra_books_if_needed()
        self._seed_test_books_if_needed()
        self._populate_descriptions()
        self.load_books()
        self._load_history()

    def _create_tables(self):
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL,
                price REAL NOT NULL,
                is_borrowed INTEGER NOT NULL DEFAULT 0,
                borrowed_date TEXT,
                due_date TEXT,
                category TEXT NOT NULL DEFAULT 'General',
                description TEXT NOT NULL DEFAULT ''
            )
        """)
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                name TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS history (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                book_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL,
                price REAL NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                event_date TEXT
            )
        """)

        history_columns = {
            row[1] for row in self.connection.execute("PRAGMA table_info(history)")
        }

        if "event_date" not in history_columns:
            self.connection.execute(
                "ALTER TABLE history ADD COLUMN event_date TEXT"
            )

        columns = {
            row[1] for row in self.connection.execute("PRAGMA table_info(books)")
        }
        if "category" not in columns:
            self.connection.execute(
                "ALTER TABLE books ADD COLUMN category TEXT NOT NULL DEFAULT 'General'"
            )
        if "description" not in columns:
            self.connection.execute(
                "ALTER TABLE books ADD COLUMN description TEXT NOT NULL DEFAULT ''"
            )
        self.connection.commit()

    def _seed_database_if_needed(self):
        seeded = self.connection.execute(
            "SELECT value FROM settings WHERE name = 'sample_books_added'"
        ).fetchone()
        if seeded is not None:
            return

        samples = [
            (1, "The Great Gatsby", "F. Scott Fitzgerald", 1925, 10.99, "General"),
            (2, "To Kill a Mockingbird", "Harper Lee", 1960, 7.99, "General"),
            (3, "1984", "George Orwell", 1949, 8.99, "General"),
        ]
        with self.connection:
            self.connection.executemany("""
                INSERT OR IGNORE INTO books (id, title, author, year, price, category)
                VALUES (?, ?, ?, ?, ?, ?)
            """, samples)
            self.connection.execute(
                "INSERT INTO settings (name, value) VALUES (?, ?)",
                ("sample_books_added", "1"),
            )
    def _seed_extra_books_if_needed(self):
        seeded = self.connection.execute(
            "SELECT value FROM settings WHERE name = 'extra_books_added'"
        ).fetchone()
        if seeded is not None:
            return
        extra_books = [
            (4, "A Christmas Carol", "Charles Dickens", 1843, 5.99, "Christmas"),
            (5, "The Nightmare Before Christmas", "Tim Burton", 1993, 6.99, "Christmas"),
            (6, "The Shining", "Stephen King", 1977, 12.99, "Horror"),
            (7, "Dracula", "Bram Stoker", 1897, 9.99, "Horror"),
            (8, "Frankenstein", "Mary Shelley", 1818, 8.99, "Horror"),
            (9, "Calculus: Early Transcendentals", "James Stewart", 2007, 150.00, "Textbook"),
            (10, "Introduction to Algorithms", "Thomas H. Cormen", 2009, 80.00, "Textbook"),
        ]
        with self.connection:
            self.connection.executemany("""
                INSERT OR IGNORE INTO books (id, title, author, year, price, category)
                VALUES (?, ?, ?, ?, ?, ?)
                """, extra_books)
            self.connection.execute(
                "INSERT INTO settings (name, value) VALUES (?, ?)",
                ("extra_books_added", "1"),
            )

    def _seed_test_books_if_needed(self):
        """Add extra books for testing filters and recommendations once."""
        seeded = self.connection.execute(
            "SELECT value FROM settings WHERE name = 'test_books_added'"
        ).fetchone()

        if seeded is not None:
            return

        test_books = [
            (11, "Pride and Prejudice", "Jane Austen", 1813, 8.99, "General"),
            (12, "The Hobbit", "J.R.R. Tolkien", 1937, 11.99, "General"),
            (13, "The Catcher in the Rye", "J.D. Salinger", 1951, 9.99, "General"),
            (14, "How the Grinch Stole Christmas!", "Dr. Seuss", 1957, 6.99, "Christmas"),
            (15, "The Polar Express", "Chris Van Allsburg", 1985, 7.99, "Christmas"),
            (16, "It", "Stephen King", 1986, 14.99, "Horror"),
            (17, "The Haunting of Hill House", "Shirley Jackson", 1959, 10.99, "Horror"),
            (18, "Python Crash Course", "Eric Matthes", 2023, 35.00, "Textbook"),
            (19, "Database System Concepts", "Abraham Silberschatz", 2019, 75.00, "Textbook"),
            (20, "Computer Networks", "Andrew S. Tanenbaum", 2021, 65.00, "Textbook"),
        ]

        with self.connection:
            self.connection.executemany("""
                INSERT OR IGNORE INTO books
                (id, title, author, year, price, category)
                VALUES (?, ?, ?, ?, ?, ?)
            """, test_books)

            self.connection.execute(
                "INSERT INTO settings (name, value) VALUES (?, ?)",
                ("test_books_added", "1"),
            )

    def load_books(self):
        rows = self.connection.execute("""
            SELECT id, title, author, year, price, is_borrowed,
                   borrowed_date, due_date, category, description
            FROM books ORDER BY id
        """).fetchall()

        self.books = []
        for row in rows:
            book = Book(row[1], row[2], row[3], row[4], row[0], row[8], row[9])
            book.is_borrowed = bool(row[5])
            book.borrow_date = date.fromisoformat(row[6]) if row[6] else None
            book.due_date = date.fromisoformat(row[7]) if row[7] else None
            self.books.append(book)

    def _load_history(self):
        self.borrow_history = []
        self.purchase_history = []
        rows = self.connection.execute("""
            SELECT action, book_id, title, author, year, price, category, event_date
            FROM history ORDER BY event_id
        """).fetchall()
        for action, book_id, title, author, year, price, category, event_date in rows:
            book = Book(title, author, year, price, book_id, category)
            book.event_date = event_date
            if action == "borrow":
                self.borrow_history.append(book)
            elif action == "purchase":
                self.purchase_history.append(book)

    def _record_history(self, action, book):
        self.connection.execute("""
            INSERT INTO history (
                action, book_id, title, author,
                year, price, category, event_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            action,
            book.id,
            book.title,
            book.author,
            book.year,
            book.price,
            book.category,
            date.today().isoformat()
        ))

    def close(self):
        self.connection.close()

    def add_book(self, book):
        if (not isinstance(book.title, str)
        or not isinstance(book.author, str)
        or type(book.id) is not int
        or book.id <= 0
        or type(book.year) is not int
        or book.year <= 0
        or not isinstance(book.price, (int, float))
        or isinstance(book.price, bool)
        or book.price < 0
        or self.search_ID(book.id) is not None):
            return False
        if not book.title.strip() or not book.author.strip() or  book.price < 0 or book.year > date.today().year or book.year < 0:
            return False
        with self.connection:
            self.connection.execute("""
                INSERT INTO books (id, title, author, year, price, category, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                book.id, book.title, book.author, book.year,
                book.price, book.category, book.description,
            ))
        self.books.append(book)
        return True
    def _populate_descriptions(self):
        descriptions = {
            1: "A wealthy man's pursuit of love and the American Dream in the Jazz Age.",
            2: "A young girl learns about justice and prejudice in the American South.",
            3: "A man struggles to preserve his freedom under an oppressive government.",
            4: "Ebenezer Scrooge is visited by three spirits who teach him the meaning of Christmas.",
            5: "Jack Skellington discovers Christmas Town and attempts to bring Christmas to Halloween Town.",
            6: "A family stays at an isolated hotel where supernatural forces threaten their lives.",
            7: "Count Dracula travels to England, spreading fear as others attempt to stop him.",
            8: "A scientist creates a living creature and struggles with the consequences of his experiment.",
            9: "A mathematics textbook covering limits, derivatives, integrals, and applications of calculus.",
            10: "A computer science textbook exploring algorithms, data structures, and computational efficiency.",
            11: "Elizabeth Bennet navigates love, family expectations, and social class in nineteenth-century England.",
            12: "Bilbo Baggins joins a group of dwarves on an adventure to reclaim their treasure from a dragon.",
            13: "Holden Caulfield struggles with growing up, identity, and alienation in New York City.",
            14: "The Grinch attempts to steal Christmas from the residents of Whoville.",
            15: "A young boy takes a magical train journey to the North Pole on Christmas Eve.",
            16: "A group of childhood friends confronts a terrifying evil haunting their hometown.",
            17: "A group investigating a mysterious mansion encounters frightening and unexplained events.",
            18: "A practical guide to learning Python through programming exercises and hands-on projects.",
            19: "A textbook introducing database design, SQL, transactions, and database management systems.",
            20: "A textbook explaining computer networking, communication protocols, and network architecture.",
        }

        with self.connection:
            self.connection.executemany(
                """
                UPDATE books
                SET description = ?
                WHERE id = ? AND description = ''
                """,
                [
                    (description, book_id)
                    for book_id, description in descriptions.items()
                ]
            )
    def display_books(self, display_strategy=None):
        if display_strategy is not None:
            return display_strategy.display_books(self.books)
        for i, book in enumerate(self.books, start=1):
            print(i)
            book.display_info()
            print()

    def search_ID(self, id):
        for book in self.books:
            if book.id == id:
                return book
        return None

    def search_title(self, title):
        for book in self.books:
            if book.title.lower() == title.lower():
                return book
        return None

    def borrow_book(self, id):
        book = self.search_ID(id)
        if book is None:
            return False, "Book not found."
        if book.is_borrowed:
            return False, f"'{book.title}' is already borrowed."

        borrowed = date.today()
        due = borrowed + timedelta(days=14)
        with self.connection:
            self.connection.execute("""
                UPDATE books SET is_borrowed = 1, borrowed_date = ?, due_date = ?
                WHERE id = ?
            """, (borrowed.isoformat(), due.isoformat(), book.id))
            self._record_history("borrow", book)

        book.is_borrowed = True
        book.borrow_date = borrowed
        book.due_date = due
        self.borrow_history.append(book)
        return True, f"You borrowed '{book.title}'. Due date: {book.due_date}."

    def return_book(self, id):
        self.last_return_fine = 0.0
        book = self.search_ID(id)
        if book is None:
            return False, "Book does not exist."
        if not book.is_borrowed:
            return False, "Book is not currently borrowed."

        fine = 0.0
        if book.due_date is not None and date.today() > book.due_date:
            fine = (date.today() - book.due_date).days * 0.50

        with self.connection:
            self.connection.execute("""
                UPDATE books
                SET is_borrowed = 0, borrowed_date = NULL, due_date = NULL
                WHERE id = ?
            """, (book.id,))

        book.is_borrowed = False
        book.borrow_date = None
        book.due_date = None
        self.last_return_fine = fine
        if fine > 0:
            return True, f"You returned '{book.title}'. Overdue fine: ${fine:.2f}."
        return True, f"You returned '{book.title}' with no fine."

    def buy_book(self, id):
        book = self.search_ID(id)
        if book is None:
            return False, "Book not found."
        if book.is_borrowed:
            return False, "Cannot purchase a borrowed book."

        with self.connection:
            self.connection.execute("DELETE FROM books WHERE id = ?", (book.id,))
            self._record_history("purchase", book)
        self.books.remove(book)
        self.purchase_history.append(book)
        return True, f"You bought '{book.title}' for ${book.price:.2f}."

    def seasonal_recommendations(self):
        """Return available books that match the current time of year.

        November and December use Christmas books. August and September use
        textbooks because they are common back-to-school months. October uses
        Horror books, and the remaining months use General books.
        """
        month = date.today().month
        if month in (11, 12):
            category = "Christmas"
        elif month == 10:
            category = "Horror"
        elif month in (8, 9):
            category = "Textbook"
        else:
            category = "General"
        return [
            book for book in self.books
            if book.category.lower() == category.lower() and not book.is_borrowed
        ]

    def personalized_recommendations(self, limit=5):
        """Return available books ranked by similarity to the user's history.

        The recommendation profile is built from books the user borrowed or
        purchased. Category is the strongest signal, followed by author and
        publication decade. Books already used by the user are excluded.
        """
        history = self.borrow_history + self.purchase_history
        available_books = [book for book in self.books if not book.is_borrowed]

        # A new user has no personalized recommendations yet. The GUI displays
        # an instructional message instead of showing unrelated books.
        if not history:
            return []

        category_counts = {}
        author_counts = {}
        decade_counts = {}

        for book in history:
            category = book.category.strip().lower()
            author = book.author.strip().lower()
            decade = (book.year // 10) * 10

            category_counts[category] = category_counts.get(category, 0) + 1
            author_counts[author] = author_counts.get(author, 0) + 1
            decade_counts[decade] = decade_counts.get(decade, 0) + 1

        previously_used_ids = {book.id for book in history}

        def score(book):
            category = book.category.strip().lower()
            author = book.author.strip().lower()
            decade = (book.year // 10) * 10

            # Category receives the most weight because it is the only
            # explicit subject/genre information in the current data model.
            return (
                category_counts.get(category, 0) * 5
                + author_counts.get(author, 0) * 3
                + decade_counts.get(decade, 0)
            )

        recommendations = [
            book for book in available_books
            if book.id not in previously_used_ids
        ]

        # Stable tie-breakers make the display predictable for the user.
        recommendations.sort(key=lambda book: (-score(book), book.title.lower()))
        return recommendations[:limit]

   
