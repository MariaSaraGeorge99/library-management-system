"""Library Management System - Tkinter GUI with an SQLite database."""
import sqlite3
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import messagebox, ttk

DB_FILE = Path(__file__).with_name("library.db")


class Database:
    """All database work lives here, separate from the GUI."""

    def __init__(self, path=DB_FILE):
        self.conn = sqlite3.connect(path)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                title     TEXT NOT NULL,
                author    TEXT NOT NULL,
                borrower  TEXT,
                issued_on TEXT
            )""")
        self.conn.commit()

    def run(self, sql, params=()):
        with self.conn:  # commits automatically
            return self.conn.execute(sql, params)

    def add_book(self, title, author):
        self.run("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))

    def search(self, text=""):
        like = f"%{text}%"
        return self.run(
            "SELECT id, title, author, borrower, issued_on FROM books "
            "WHERE title LIKE ? OR author LIKE ? ORDER BY title",
            (like, like)).fetchall()

    def issue(self, book_id, borrower):
        """Return True if the book was available and is now issued."""
        cur = self.run(
            "UPDATE books SET borrower = ?, issued_on = ? "
            "WHERE id = ? AND borrower IS NULL",
            (borrower, date.today().isoformat(), book_id))
        return cur.rowcount == 1

    def give_back(self, book_id):
        """Return True if the book was issued and is now returned."""
        cur = self.run(
            "UPDATE books SET borrower = NULL, issued_on = NULL "
            "WHERE id = ? AND borrower IS NOT NULL", (book_id,))
        return cur.rowcount == 1

    def delete(self, book_id):
        """Only books that are not issued can be deleted."""
        cur = self.run("DELETE FROM books WHERE id = ? AND borrower IS NULL", (book_id,))
        return cur.rowcount == 1


class LibraryApp:
    def __init__(self, root, db):
        self.db = db
        root.title("Library Management System")
        root.geometry("800x480")

        self.title_var = tk.StringVar()
        self.author_var = tk.StringVar()
        self.borrower_var = tk.StringVar()
        self.search_var = tk.StringVar()

        form = ttk.Frame(root, padding=10)
        form.pack(fill="x")
        self.field(form, "Title", self.title_var, 0, 0)
        self.field(form, "Author", self.author_var, 0, 2)
        ttk.Button(form, text="Add Book", command=self.add_book).grid(row=0, column=4, padx=5)
        self.field(form, "Borrower", self.borrower_var, 1, 0)
        self.field(form, "Search", self.search_var, 1, 2)
        self.search_var.trace_add("write", lambda *_: self.refresh())

        columns = ("ID", "Title", "Author", "Borrower", "Issued On")
        self.table = ttk.Treeview(root, columns=columns, show="headings", selectmode="browse")
        for name, width in zip(columns, (50, 240, 180, 150, 100)):
            self.table.heading(name, text=name)
            self.table.column(name, width=width)
        self.table.pack(fill="both", expand=True, padx=10)

        buttons = ttk.Frame(root, padding=10)
        buttons.pack()
        for text, command in (("Issue", self.issue_book),
                              ("Return", self.return_book),
                              ("Delete", self.delete_book)):
            ttk.Button(buttons, text=text, command=command).pack(side="left", padx=5)

        self.refresh()

    def field(self, parent, label, var, row, col):
        ttk.Label(parent, text=label).grid(row=row, column=col, padx=5, pady=4, sticky="w")
        ttk.Entry(parent, textvariable=var, width=28).grid(row=row, column=col + 1, padx=5)

    def refresh(self):
        self.table.delete(*self.table.get_children())
        for row in self.db.search(self.search_var.get().strip()):
            values = ["" if v is None else v for v in row]
            self.table.insert("", "end", iid=str(row[0]), values=values)

    def selected_id(self):
        selection = self.table.selection()
        if not selection:
            messagebox.showwarning("No book selected", "Please select a book first.")
            return None
        return int(selection[0])

    def add_book(self):
        title = self.title_var.get().strip()
        author = self.author_var.get().strip()
        if not title or not author:
            messagebox.showwarning("Missing details", "Enter both title and author.")
            return
        self.db.add_book(title, author)
        self.title_var.set("")
        self.author_var.set("")
        self.refresh()

    def issue_book(self):
        book_id = self.selected_id()
        if book_id is None:
            return
        borrower = self.borrower_var.get().strip()
        if not borrower:
            messagebox.showwarning("Missing details", "Enter the borrower's name.")
        elif self.db.issue(book_id, borrower):
            self.borrower_var.set("")
            self.refresh()
        else:
            messagebox.showinfo("Not available", "This book is already issued.")

    def return_book(self):
        book_id = self.selected_id()
        if book_id is None:
            return
        if self.db.give_back(book_id):
            self.refresh()
        else:
            messagebox.showinfo("Not issued", "This book is not issued.")

    def delete_book(self):
        book_id = self.selected_id()
        if book_id is None or not messagebox.askyesno("Confirm", "Delete this book?"):
            return
        if self.db.delete(book_id):
            self.refresh()
        else:
            messagebox.showinfo("Cannot delete", "Return the book before deleting it.")


if __name__ == "__main__":
    window = tk.Tk()
    LibraryApp(window, Database())
    window.mainloop()
