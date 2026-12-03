from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Book, Student, BorrowTransaction

@login_required
def dashboard_redirect(request):
    # Check if the logged-in User is linked to a Librarian or Student profile
    if hasattr(request.user, 'librarian'):
        return redirect('librarian_dashboard')
    elif hasattr(request.user, 'student'):
        return redirect('student_dashboard')
    elif request.user.is_superuser:
        return redirect('/admin/')
    else:
        return redirect('catalog')

@login_required
def librarian_dashboard(request):
    if not hasattr(request.user, 'librarian'):
        return redirect('catalog')
    
    active_loans = BorrowTransaction.objects.filter(return_date__isnull=True).order_by('due_date')
    books = Book.objects.all()
    available_books = Book.objects.filter(is_available=True)
    students = Student.objects.all()
    students_with_fines = Student.objects.filter(unpaid_fines__gt=0)

    return render(request, 'libraryapp/librarian_dashboard.html', {
        'librarian': request.user.librarian,
        'active_loans': active_loans,
        'books': books,
        'available_books': available_books,
        'students': students,
        'students_with_fines': students_with_fines,
    })

@login_required
def student_dashboard(request):
    if not hasattr(request.user, 'student'):
        return redirect('catalog')
    
    student = request.user.student
    my_loans = BorrowTransaction.objects.filter(student=student).order_by('-borrow_date')
    return render(request, 'libraryapp/student_dashboard.html', {
        'student': student,
        'my_loans': my_loans
    })

@login_required
def borrow_book(request, book_id=None):
    if request.method != 'POST':
        return redirect('catalog')

    # Determine the Book (from URL for student self-borrow, or from POST dropdown for librarian)
    target_book_id = book_id or request.POST.get('book_id')
    book = get_object_or_404(Book, id=target_book_id)

    # Determine Student & Librarian based on who submitted the form
    if hasattr(request.user, 'librarian'):
        student = get_object_or_404(Student, id=request.POST.get('student_id'))
        librarian = request.user.librarian
        days = int(request.POST.get('loan_days', 7))
        redirect_target = 'librarian_dashboard'
    elif hasattr(request.user, 'student'):
        student = request.user.student
        librarian = None
        days = 7
        redirect_target = 'student_dashboard'
    else:
        messages.error(request, "Only registered students or librarians can process checkouts.")
        return redirect('catalog')

    # Build an unsaved transaction instance to run your model's can_checkout() validation
    due_date = timezone.now().date() + timedelta(days=days)
    transaction = BorrowTransaction(
        student=student,
        librarian=librarian,
        book=book,
        due_date=due_date
    )

    if transaction.can_checkout():
        transaction.save()
        book.is_available = False
        book.save()
        messages.success(request, f"Checked out '{book.book_name}' to {student.std_name}. Due on {due_date}.")
    else:
        messages.error(
            request,
            f"Checkout blocked for {student.std_name}: Student has unpaid fines (₱{student.unpaid_fines}), an overdue book, or the book is unavailable."
        )

    return redirect(redirect_target)

@login_required
def return_book(request, transaction_id):
    if not hasattr(request.user, 'librarian') or request.method != 'POST':
        return redirect('catalog')

    transaction = get_object_or_404(BorrowTransaction, id=transaction_id, return_date__isnull=True)
    transaction.process_return(daily_rate=20)

    if transaction.late_fee > 0:
        messages.warning(
            request,
            f"Returned '{transaction.book.book_name}' late. Assessed ₱{transaction.late_fee} late fee to {transaction.student.std_name}."
        )
    else:
        messages.success(request, f"Returned '{transaction.book.book_name}' on time.")

    return redirect('librarian_dashboard')

@login_required
def clear_fines(request, student_id):
    if not hasattr(request.user, 'librarian') or request.method != 'POST':
        return redirect('catalog')

    student = get_object_or_404(Student, id=student_id)
    student.unpaid_fines = 0
    student.save()
    messages.success(request, f"Cleared all unpaid fines for {student.std_name}.")
    return redirect('librarian_dashboard')

def home_view(request):
    # Extract all books from the SQLite database
    all_books = Book.objects.all()
    
    # Package the books into a dictionary to send to the HTML file
    context = {
        'books': all_books
    }
    
    # Render the catalog page using the context
    return render(request, 'libraryapp/catalog.html', context)