"""
URL Configuration for the Quote Management System.

Defines URL patterns organized by user role:
- General: Authentication and dashboard
- Sales: Quote creation and notes
- Headquarters: Quote modification and processing
- Admin: Employee management and reporting
"""

from django.urls import path
from django.conf.urls.static import static
from django.conf import settings
from . import views

urlpatterns = [
    # ========================================================================
    # General URLs - Authentication and Dashboard
    # ========================================================================
    path('', views.login_view, name='login'),
    path('logout', views.logout, name='logout'),
    path('dashboard', views.dashboard, name='dashboard'),
    
    # ========================================================================
    # Sales URLs - Quote Creation and Management
    # ========================================================================
    path('create_quote', views.create_quote, name='create_quote'),
    path('create_note', views.create_note, name='create_note'),
    path('create_contact', views.input_contact, name='create_contact'),
    path('select_customer', views.create_quote, name='select_customer'), 
    path('clear_quote', views.clear_quote, name='clear_quote'), 
    path('add_note', views.add_note, name='add_note'),  
    
    # ========================================================================
    # Headquarters URLs - Quote Modification and Processing
    # ========================================================================
    path('modify_note', views.modify_quote, name='modify_quote'),
    path('view_quotes', views.view_quote, name='view_quote'),
    path('process_quote', views.process_quote, name='process_quote'),
     
    # ========================================================================
    # Admin URLs - Employee Management and Reporting
    # ========================================================================
    path('sign_up', views.sign_up, name='sign_up'),
    path('admin_dash', views.admin_dash, name='admin_dash'),
    path('deactive_user', views.deactive_user, name='deactive_user'),
    path('generate_report', views.view_report, name='generate_report'),
    path('quote_report', views.report, name='quote_report'),
    path('edit_emp/<str:associate_id>/', views.edit_emp, name='edit_emp'),
    path('manage_emp', views.manage_emp, name='manage_emp'),
]

# Static and media files configuration
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
