import tkinter as tk
from tkinter import ttk, messagebox

from AvailableDisplayStrategy import AvailableDisplayStrategy
from DisplayStrategy import AllDisplayStrategy
from Library import Library


def startGUI():
    root = tk.Tk()
    root.title("Online Library")
    root.geometry("900x390")
    root.resizable(False, False)

    library = Library()
    display_strategy = AllDisplayStrategy()

    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill="both", expand=True)

    ttk.Label(
        main_frame,
        text="Online Library",
        font=("Arial", 24, "bold")
    ).pack(anchor="w")

    ttk.Label(
        main_frame,
        text="Select a book and choose an action",
        font=("Arial", 13)
    ).pack(anchor="w", pady=(5, 15))

    filter_frame = ttk.Frame(main_frame)
    filter_frame.pack(fill="x", pady=(0, 10))

    ttk.Label(filter_frame, text="Display:").pack(side="left")

    filter_var = tk.StringVar(value="All Books")
    filter_box = tk.OptionMenu(
        filter_frame,
        filter_var,
        "All Books",
        "Available Books",
        "Seasonal Recommendations",
        "For You",
        command=lambda _value: change_display_strategy()
    )
    filter_box.config(
        width=23,
        bg="white",
        fg="black",
        activebackground="#d9eaff",
        activeforeground="black",
        highlightthickness=0,
        anchor="w"
    )
    filter_box["menu"].config(
        bg="white",
        fg="black",
        activebackground="#d9eaff",
        activeforeground="black"
    )
    filter_box.pack(side="left", padx=(8, 0))
    search_var = tk.StringVar()
    search_entry = ttk.Entry(
    filter_frame,
    textvariable=search_var,
    width=20
    )
    search_entry.pack(side="left", padx=(10, 0))
    clear_button = ttk.Button(
    filter_frame,
    text="Clear",
    command=lambda: search_var.set("")
    )   
    clear_button.pack(side="left", padx=(5, 0))

    recommendation_message = ttk.Label(
        main_frame,
        text="",
        foreground="white"
    )
    recommendation_message.pack(anchor="w", pady=(0, 8))

    
    content_frame = ttk.Frame(main_frame)
    content_frame.pack(fill="both", expand=True)

    # Keep the table on the left and the action buttons on the right.
    table_frame = ttk.Frame(content_frame, width=585, height=725)
    table_frame.pack(side="left", fill="both", expand=True, padx=(0, 15))
    table_frame.pack_propagate(False)

    columns = ("ID", "Title", "Author", "Year", "Price", "Status", "Due Date")
    book_table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        height=8
    )

    for column in columns:
        book_table.heading(column, text=column)

    book_table.column("ID", width=45, anchor="center")
    book_table.column("Title", width=155)
    book_table.column("Author", width=145)
    book_table.column("Year", width=55, anchor="center")
    book_table.column("Price", width=65, anchor="center")
    book_table.column("Status", width=85, anchor="center")
    book_table.column("Due Date", width=105, anchor="center")
    book_table.pack(side="left", fill="both", expand=True)

    scrollbar = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=book_table.yview
    )
    scrollbar.pack(side="right", fill="y")
    book_table.configure(yscrollcommand=scrollbar.set)

    # Show the complete title when the user hovers over the Title column.
    book_tooltip = None
    book_tooltip_row = None

    def hide_book_tooltip(_event=None):
        nonlocal book_tooltip, book_tooltip_row

        if book_tooltip is not None:
            book_tooltip.destroy()
            book_tooltip = None

        book_tooltip_row = None

    def show_book_tooltip(event):
        nonlocal book_tooltip, book_tooltip_row

        row_id = book_table.identify_row(event.y)
        column_id = book_table.identify_column(event.x)

        if not row_id or column_id != "#2":
            hide_book_tooltip()
            return

        if row_id == book_tooltip_row:
            return

        title = book_table.set(row_id, "Title")
        hide_book_tooltip()
        book_tooltip_row = row_id

        book_tooltip = tk.Toplevel(root)
        book_tooltip.wm_overrideredirect(True)
        book_tooltip.configure(bg="white")

        tooltip_label = tk.Label(
            book_tooltip,
            text=title,
            bg="white",
            fg="black",
            relief="solid",
            borderwidth=1,
            padx=6,
            pady=3
        )
        tooltip_label.pack()

        book_tooltip.geometry(
            f"+{event.x_root + 12}+{event.y_root + 12}"
        )

    book_table.bind("<Motion>", show_book_tooltip)
    book_table.bind("<Leave>", hide_book_tooltip)
    book_table.bind("<Button-1>", hide_book_tooltip)

    def refresh_table():
        hide_book_tooltip()
        library.load_books()

        if filter_var.get() == "For You" and not library.borrow_history and not library.purchase_history:
            recommendation_message.config(
                text="No recommendation yet, start borrowing for us to build your For You page!"
            )
        else:
            recommendation_message.config(text="")

        for item in book_table.get_children():
            book_table.delete(item)

        if filter_var.get() == "Seasonal Recommendations":
            books_to_display = library.seasonal_recommendations()
        elif filter_var.get() == "For You":
            books_to_display = library.personalized_recommendations()
        else:
            books_to_display = library.display_books(display_strategy)

        search_text = search_var.get().strip().lower()

        books_to_display = [
            book for book in books_to_display
            if search_text in book.title.lower()
        ]

        for book in books_to_display:
            status = "Borrowed" if book.is_borrowed else "Available"
            due_date = str(book.due_date) if book.due_date else "-"
            book_table.insert(
                "",
                tk.END,
                values=(
                    book.id,
                    book.title,
                    book.author,
                    book.year,
                    f"${book.price:.2f}",
                    status,
                    due_date
                )
            )

    search_var.trace_add("write", lambda *_: refresh_table())
    def change_display_strategy(_event=None):
        nonlocal display_strategy

        if filter_var.get() == "Available Books":
            display_strategy = AvailableDisplayStrategy()
        else:
            display_strategy = AllDisplayStrategy()

        refresh_table()

    def get_selected_book():
        selected_items = book_table.selection()

        if not selected_items:
            status_label.config(text="Please select a book first.")
            return None

        values = book_table.item(selected_items[0], "values")
        return library.search_ID(int(values[0]))

    def show_book_details(_event=None):
        book = get_selected_book()
        if book is None:
            return
        
        details_window = tk.Toplevel(root)
        details_window.title("Book Details")
        details_window.geometry("400x550")

        ttk.Label(
            details_window,
            text=book.title,
            font=("Arial", 16, "bold"),
            wraplength=360
        ).pack(pady=15)
        ttk.Label(
            details_window,
            text=f"Author: {book.author}"
        ).pack(anchor="w", padx=20, pady=5)
        ttk.Label(
            details_window,
            text=f"Publication Year: {book.year}"
        ).pack(anchor="w", padx=20, pady=5)
        ttk.Label(
            details_window,
            text=f"Category: {book.category}"
        ).pack(anchor="w", padx=20, pady=5)
        ttk.Label(
            details_window,
            text=f"Price: ${book.price:.2f}"
        ).pack(anchor="w", padx=20, pady=5)

        status = "Borrowed" if book.is_borrowed else "Available"

        ttk.Label(
            details_window,
            text=f"Status: {status}"
        ).pack(anchor="w", padx=20, pady=5)

        borrow_date = str(book.borrow_date) if book.borrow_date else "-"
        due_date = str(book.due_date) if book.due_date else "-"
        ttk.Label(
            details_window,
            text=f"Borrow Date: {borrow_date}"
        ).pack(anchor="w", padx=20, pady=5)
        ttk.Label(
            details_window,
            text=f"Due Date: {due_date}"
        ).pack(anchor="w", padx=20, pady=5)
        ttk.Button(
            details_window,
            text="Close",
            command=details_window.destroy
        ).pack(pady=15)
        ttk.Separator(
            details_window,
            orient="horizontal"
        ).pack(fill="x", padx=20, pady=10)
        ttk.Label(
            details_window,
            text="Description:",
            font=("Arial", 11, "bold")
        ).pack(anchor="w", padx=20)
        ttk.Label(
            details_window,
            text=book.description if book.description else "No description available.",
            wraplength=350,
            justify="left"
        ).pack(anchor="w", padx=20, pady=(5, 10))
        
    book_table.bind("<Double-1>", show_book_details)
    
    def show_history():
        history_window = tk.Toplevel(root)
        history_window.title("Library History")
        history_window.geometry("600x400")
        
        ttk.Label(
            history_window,
            text="Borrowing & Purchase History",
            font=("Arial", 16, "bold")
            ).pack(pady=15)

        columns = ("Action", "Book", "Date", "Price")

        history_table = ttk.Treeview(
            history_window,
            columns=columns,
            show="headings",
            height=12
        )

        for column in columns:
            history_table.heading(column, text=column)
            
        history_table.column("Action", width=100, anchor="center")
        history_table.column("Book", width=230)
        history_table.column("Date", width=100, anchor="center")
        history_table.column("Price", width=100, anchor="center")
        history_table.pack(fill="both", expand=True, padx=20, pady=10)

        for book in library.borrow_history:
            history_table.insert(
                "",
                tk.END,
                values=("Borrowed", book.title, book.event_date or "-", "-")
            )

        for book in library.purchase_history:
            history_table.insert(
                "",
                tk.END,
                values=("Purchased", book.title, book.event_date or "-", f"${book.price:.2f}")
            )
    def borrow_selected():
        book = get_selected_book()
        if book is not None:
            success, message = library.borrow_book(book.id)
            status_label.config(text=message)
            refresh_table()

    def return_selected():
        book = get_selected_book()
        if book is not None:
            success, message = library.return_book(book.id)
            status_label.config(text=message)
            if success and library.last_return_fine > 0:
                messagebox.showinfo(
                    "Overdue Fine", f"You have an overdue fine of ${library.last_return_fine:.2f}."
                )
            refresh_table()

    def buy_selected():
        book = get_selected_book()
        if book is not None:
            success, message = library.buy_book(book.id)
            status_label.config(text=message)
            refresh_table()

    button_frame = ttk.LabelFrame(
        content_frame,
        text="Actions",
        padding=10,
        width=115,
        height=245
    )
    button_frame.pack(side="right", fill="y")
    button_frame.pack_propagate(False)

    ttk.Button(
        button_frame,
        text="Borrow",
        command=borrow_selected
    ).pack(fill="x", pady=(10, 8))

    ttk.Button(
        button_frame,
        text="Return",
        command=return_selected
    ).pack(fill="x", pady=8)

    ttk.Button(
        button_frame,
        text="Buy",
        command=buy_selected
    ).pack(fill="x", pady=8)

    ttk.Button(
        button_frame,
        text="History",
        command=show_history
    ).pack(fill="x", pady=8)

    status_label = ttk.Label(
        main_frame,
        text="Select a book to begin.",
        foreground="green"
    )
    status_label.pack(anchor="w", pady=(12, 0))

    def close_program():
        library.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_program)
    refresh_table()
    root.mainloop()


if __name__ == "__main__":
    startGUI()
