from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home_view, name='catalog'),
    # --
    path('login/', auth_views.LoginView.as_view(template_name='libraryapp/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('redirect/', views.dashboard_redirect, name='dashboard_redirect'),
    path('librarian/', views.librarian_dashboard, name='librarian_dashboard'),
    path('student/', views.student_dashboard, name='student_dashboard'),
    
    # Checkout, Return & Fine Management
    path('borrow/', views.borrow_book, name='librarian_borrow'),
    path('borrow/<int:book_id>/', views.borrow_book, name='student_borrow'),
    path('return/<int:transaction_id>/', views.return_book, name='return_book'),
    path('clear-fines/<int:student_id>/', views.clear_fines, name='clear_fines'),
]