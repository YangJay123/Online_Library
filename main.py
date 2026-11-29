import tkinter as tk
from tkinter import ttk

from AvailableDisplayStrategy import AvailableDisplayStrategy
from DisplayStrategy import AllDisplayStrategy
from Library import Library


def startGUI():
    root = tk.Tk()
    root.title("Online Library")
    root.geometry("760x390")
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
    table_frame = ttk.Frame(content_frame, width=585, height=245)
    table_frame.pack(side="left", fill="both", expand=True, padx=(0, 15))
    table_frame.pack_propagate(False)

    columns = ("ID", "Title", "Author", "Year", "Price", "Status")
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
            book_table.insert(
                "",
                tk.END,
                values=(
                    book.id,
                    book.title,
                    book.author,
                    book.year,
                    f"${book.price:.2f}",
                    status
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
