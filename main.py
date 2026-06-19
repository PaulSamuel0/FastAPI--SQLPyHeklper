from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from sqlpyhelper.db_helper import SQLPyHelper


app  = FastAPI()

DB_PATH = "books.db"


def get_db():
    db = SQLPyHelper(db_type='sqlite', database=DB_PATH)
    try:
        yield db
    finally:
        db.close()



def init_db():
    with SQLPyHelper (db_type='sqlite', database=DB_PATH) as db:
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
                Authors_name TEXT NOT NULL,
                price DECIMAL NOT NULL

                )
                
            """
        )


init_db()


class ItemCreate(BaseModel):
    Authors_name: str
    description: Optional[str] = None
    price: float


class Item(BaseModel):
     id: int


def row_to_books(row) -> Item:
     return Item(id=row[0], Authors_name=row[1], price=row[2])



@app.post("/books", response_model=Item, status_code=201)
def create_books(books: ItemCreate, db: SQLPyHelper = Depends(get_db)):
    db.execute_query(
        "INSERT INTO books (name,  price) VALUES(?, ?, ?)",
        (books.name, books.price)
        )
    
    row = db.fech_one()
    db.execute_query("SELECT* FROM books WHERE id = last_insert_rowid()")
    row = db.fetch_one()
    return row_to_books(row)


@app.get("/books", response_model=list[Item])
def list_books(db: SQLPyHelper = Depends(get_db)):
    db.execute_query(
        "SELECT* FROM books"

    )
    rows = db.fech_all()
    return [row_to_books(r) for r in rows]


@app.get("/books/{book_id}", response_model=Item)
def get_book(book_id: int, db: SQLPyHelper = Depends(get_db)):
    row = db.fetch_param("books", "id", book_id)
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    return row_to_book(row[0])


@app.put("/books/ {book_id}", response_model=Item, status_code=201)
def update_book(book_id: int, book: ItemCreate, db: SQLPyHelper = Depends(get_db)):
    existing = db.fetch_one("books", "id", book_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Item not found")
    db.execute_query(
        "UPDATE  books SET name =? description =? price =? WHERE id = ?",
        (book.name, book.description, book.price, book_id)

    )
    row = db.fech_by_param("books", "id", book_id)
    db.execute_query("SELECT* FROM books WHERE id = last_insert_rowid()")
    return row_to_book(row[0])


@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int, db: SQLPyHelper = Depends(get_db)):
    existing = db.fetch_one("books", "id", book_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Item not found")
    db.execute_query("DELETE FROM books WHERE id =?", book_id)