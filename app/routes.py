import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix='/api/v1')

LOAN_DAYS = 14
FINE_PER_DAY = 2
MAX_BOOKS_PER_MEMBER = 3


def active_loans(db: Session, **filters):
    query = select(func.count()).select_from(models.Loan).where(models.Loan.returned_on.is_(None))
    for column, value in filters.items():
        query = query.where(getattr(models.Loan, column) == value)
    return db.scalar(query)


def book_out(db: Session, book: models.Book):
    available = book.copies - active_loans(db, book_id=book.id)
    return schemas.BookOut(
        id=book.id, isbn=book.isbn, title=book.title, author=book.author,
        copies=book.copies, available=available,
    )


def get_or_404(db: Session, model, item_id: int, label: str):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f'{label} not found')
    return item


# ---------- books ----------
@router.post('/books', response_model=schemas.BookOut, status_code=201, tags=['books'])
def add_book(data: schemas.BookIn, db: Session = Depends(get_db)):
    book = models.Book(**data.model_dump())
    db.add(book)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail='ISBN already exists')
    db.refresh(book)
    return book_out(db, book)


@router.get('/books', response_model=list[schemas.BookOut], tags=['books'])
def list_books(search: str | None = None, db: Session = Depends(get_db)):
    query = select(models.Book).order_by(models.Book.title)
    if search:
        query = query.where(models.Book.title.contains(search))
    return [book_out(db, book) for book in db.scalars(query).all()]


@router.get('/books/{book_id}', response_model=schemas.BookOut, tags=['books'])
def get_book(book_id: int, db: Session = Depends(get_db)):
    return book_out(db, get_or_404(db, models.Book, book_id, 'Book'))


# ---------- members ----------
@router.post('/members', response_model=schemas.MemberOut, status_code=201, tags=['members'])
def add_member(data: schemas.MemberIn, db: Session = Depends(get_db)):
    member = models.Member(**data.model_dump())
    db.add(member)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail='Email already exists')
    db.refresh(member)
    return member


@router.get('/members', response_model=list[schemas.MemberOut], tags=['members'])
def list_members(db: Session = Depends(get_db)):
    return db.scalars(select(models.Member).order_by(models.Member.name)).all()


@router.get('/members/{member_id}/loans', response_model=list[schemas.LoanOut], tags=['members'])
def member_loans(member_id: int, db: Session = Depends(get_db)):
    get_or_404(db, models.Member, member_id, 'Member')
    return db.scalars(
        select(models.Loan).where(models.Loan.member_id == member_id).order_by(models.Loan.id)
    ).all()


# ---------- loans ----------
@router.post('/loans/issue', response_model=schemas.LoanOut, status_code=201, tags=['loans'])
def issue_book(data: schemas.IssueIn, db: Session = Depends(get_db)):
    book = get_or_404(db, models.Book, data.book_id, 'Book')
    get_or_404(db, models.Member, data.member_id, 'Member')
    if book.copies - active_loans(db, book_id=book.id) <= 0:
        raise HTTPException(status_code=409, detail='No copies available')
    if active_loans(db, member_id=data.member_id) >= MAX_BOOKS_PER_MEMBER:
        raise HTTPException(status_code=409, detail=f'Member already has {MAX_BOOKS_PER_MEMBER} books')
    loan = models.Loan(
        book_id=data.book_id,
        member_id=data.member_id,
        issued_on=data.issued_on,
        due_on=data.issued_on + dt.timedelta(days=LOAN_DAYS),
        fine=0,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan


@router.post('/loans/{loan_id}/return', response_model=schemas.LoanOut, tags=['loans'])
def return_book(loan_id: int, returned_on: dt.date | None = None, db: Session = Depends(get_db)):
    loan = get_or_404(db, models.Loan, loan_id, 'Loan')
    if loan.returned_on is not None:
        raise HTTPException(status_code=409, detail='Book already returned')
    loan.returned_on = returned_on or dt.date.today()
    late_days = max(0, (loan.returned_on - loan.due_on).days)
    loan.fine = late_days * FINE_PER_DAY
    db.commit()
    db.refresh(loan)
    return loan


@router.get('/loans', response_model=list[schemas.LoanOut], tags=['loans'])
def list_loans(active: bool = False, db: Session = Depends(get_db)):
    query = select(models.Loan).order_by(models.Loan.id)
    if active:
        query = query.where(models.Loan.returned_on.is_(None))
    return db.scalars(query).all()
