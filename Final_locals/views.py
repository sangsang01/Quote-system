"""
Views for the Quote Management System.

This module contains all view functions for handling quote creation, modification,
employee management, reporting, and order processing. Views are organized by role:
- General: Login, logout, dashboard
- Sales: Quote creation, notes
- Headquarters: Quote modification, authorization, order processing
- Admin: Employee management, reporting, system administration
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.hashers import check_password, make_password
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db.models import Q, Sum
from django.utils import timezone
from datetime import datetime
import calendar
import random
import string
import json
import urllib.request
from decimal import Decimal

from .models import (
    Employee, Customer, Item, Quote, Quote_line_item, 
    Quote_note, Quote_status, Authorized_order, Discount, Contact
)
from .forms import EmployeeSignUpForm


# ============================================================================
# GENERAL VIEWS - Authentication and Dashboard
# ============================================================================

def login_view(request):
    """
    Handle user login for employees with different roles.
    
    Validates credentials against the Employee model and establishes
    a session. Redirects to appropriate dashboard based on user role.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Login page or redirect to dashboard
    """
    error = None
    if request.method == 'POST': 
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        
        if not username or not password: 
            error = "Username and password are required"
        else:          
            # Validate the user
            user = Employee.objects.filter(emp_username=username).first()
            if user and check_password(password, user.emp_password) and user.status == 'ACTIVE':
                request.session['emp_id'] = user.emp_id
                # Store a user-friendly position name
                request.session['position'] = user.position
                request.session['show_welcome'] = True
                request.session.modified = True
                
                #If the user is the admin 
                if user.position == Employee.Role.ADMIN:
                    return redirect('admin_dash')
            
                return redirect('dashboard')
                
            
            else:
                error = "Invalid username or password. Please try to enter again!"

    return render(request, 'locals/login_page.html', {
        'error': error,
    })

def logout(request):
    """
    Log out the current user and clear session data.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Redirect to login page
    """
    request.session.flush()
    return redirect('login')


def dashboard(request):
    """
    Display main dashboard with product catalog.
    
    Shows welcome message after login and displays all available items.
    Accessible to all authenticated users.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Dashboard page with items
    """
    emp_id = request.session.get('emp_id')
    items = Item.objects.all()
    success = None
    
    # Show welcome message only after login
    if emp_id and request.session.get('show_welcome', False): 
        employee = Employee.objects.filter(emp_id=emp_id).first()
        success = f"Hello {employee.emp_firstname}"
        # Remove the flag so message won't show again until next login
        request.session['show_welcome'] = False
        
    return render(request, 'locals/dashboard.html', {
        'items': items,
        'success': success
    })

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def generate_order_number():
    """
    Generate a unique random order number for quotes.
    
    Format: Q-XXXXXXXX where X is alphanumeric
    
    Returns:
        str: Generated order number
    """
    characters = string.ascii_uppercase + string.digits
    random_part = ''.join(random.choices(characters, k=8))
    return f"Q-{random_part}"


def recalculate_total_amount(quote_id):
    """
    Calculate the total amount for a quote based on line items.
    
    Sums up (unit_price × quantity) for all line items in the quote.
    
    Args:
        quote_id: ID of the quote to calculate
        
    Returns:
        Decimal: Total amount for the quote
    """
    total = Decimal(0.0) 
    line_items = Quote_line_item.objects.filter(quote_id=quote_id)
    for item in line_items:
        total += item.unit_price * Decimal(item.quantity)
    return total


# ============================================================================
# SALES VIEWS - Quote Creation and Management
# ============================================================================

def create_quote(request):
    """
    Main quote creation interface for sales staff.
    
    Allows sales staff to:
    - Search and select customers
    - Add items to quotes
    - Manage quote line items
    - Finalize quotes for submission to HQ
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Quote creation page
    """
    user_input = ''
    success = None
    selected_customer = None
    quote = None
    quote_items = None
    customer_email = None
    notes = None
    items = Item.objects.all()
    customers = Customer.objects.all()[:20]
    customers_filtered = None  # Initialize this variable early
    
    if request.method == 'POST':
        #get the information from the user to create the quote 
        emp_id = request.session.get('emp_id')
        employee = Employee.objects.get(emp_id = emp_id)

        # Check for the confirmation button first
        if 'confirm_customer' in request.POST:
            customer_id = request.POST.get('confirm_customer')
            selected_customer = Customer.objects.get(custid=customer_id)
            
            # Create a new quote for this customer
            if selected_customer:
                # Create the default quote    
                quote = Quote.objects.create(
                    order_number=generate_order_number(),
                    custid=selected_customer,
                    associate_id=employee.associate_id,
                    status_id=Quote_status.objects.get(status_id=1),
                    amount=0.0, 
                    commission=5.0
                )
                
                # Save the default quote
                quote.save()
                request.session['quote_id'] = quote.quote_id
                request.session['custid'] = selected_customer.custid
                request.session.modified = True
                success = f"Quote created for {selected_customer.name}"
            else:
                success = "No customer found. Please try again with different term!"
                
            # Get updated quote items
            if quote:
                quote_items = Quote_line_item.objects.filter(quote_id=quote.quote_id)
                notes = Quote_note.objects.filter(quote_id=quote.quote_id)

        # Then handle the search functionality
        elif 'select_customer' in request.POST:
            user_input = request.POST.get('input_select_customer', '')
            
            if user_input: 
                if user_input.isdigit(): 
                    customers_filtered = Customer.objects.filter(Q(custid=user_input))
                else:                                     
                    customers_filtered = Customer.objects.filter(
                        Q(name__icontains=user_input) | 
                        Q(contact__icontains=user_input)
                    )
            else:
                success = "Please enter a search term."
                
        # Process the cart
        elif 'process_cart' in request.POST and 'cart' in request.session:
            cart = request.session['cart']
            quote_id = request.session.get('quote_id')
            
            if quote_id:
                quote = Quote.objects.get(quote_id=quote_id)
                total_amount = 0.0 
                
                for cart_items in cart['items']:
                    quote_items = Quote_line_item.objects.create(
                        quote_id = quote,
                        part_id =  Item.objects.get(part_id = cart_items['part_id']),
                        quantity = int(cart_items['quantity']),
                        unit_price = float(cart_items['unit_price'])
                    )
                    total_amount += int(cart_items['quantity']) * float(cart_items['unit_price'])
                    
                # Update quote total and save
                quote.amount = total_amount 
                quote.save()
                
                # Clean up the cart
                del request.session['cart']
                request.session.modified = True
                
                # Get updated quote items
                quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                notes = Quote_note.objects.filter(quote_id=quote_id)
                success = "Cart items added to quote"
        
        # Handle adding an item directly to the quote
        elif 'add_item' in request.POST: 
            quote_id = request.session.get('quote_id')
            
            if quote_id:
                part_id = request.POST.get('part_id')
                quantity = int(request.POST.get('quantity', 1))
                
                quote = Quote.objects.get(quote_id=quote_id) 
                item = Item.objects.get(part_id=part_id)
                existing_item = Quote_line_item.objects.filter(quote_id=quote_id, part_id=item.part_id).first() 
                
                # Handle if the item already exists in the system
                if existing_item: 
                    existing_item.quantity += quantity
                    existing_item.save() 
                else:
                    Quote_line_item.objects.create(
                        quote_id=quote,
                        part_id=item,
                        quantity=quantity,
                        unit_price=item.price 
                    )
                    
                # Recalculate the total amount         
                quote.amount = recalculate_total_amount(quote_id)
                quote.save()
            else:
                success = "Please select a customer first to create a quote"
            
            # Get updated quote items regardless of whether the operation succeeded
            if quote_id:
                quote = Quote.objects.get(quote_id=quote_id)
                quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                notes = Quote_note.objects.filter(quote_id=quote_id)
                selected_customer = quote.custid
        
        # Handle removing an item
        elif 'remove_item' in request.POST:
            quote_id = request.session.get('quote_id')
            item_id = request.POST.get('part_id')  # Changed from session to POST data
            quantity = int(request.POST.get('quantity', 1))  # Changed from session to POST data
            
            if quote_id and item_id:
                quote = Quote.objects.get(quote_id=quote_id)
                
                # Check if the item exists
                quote_line_item = Quote_line_item.objects.filter(quote_id=quote_id, part_id=item_id).first()
                if quote_line_item:
                    if quote_line_item.quantity <= quantity:
                        # Remove the entire line item if quantity is equal or less
                        quote_line_item.delete()
                    else:
                        # Reduce the quantity
                        quote_line_item.quantity -= quantity
                        quote_line_item.save()
                    
                    # Recalculate the total amount in quote
                    quote.amount = recalculate_total_amount(quote_id)
                    quote.save()
                
                # Get updated quote items
                quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                notes = Quote_note.objects.filter(quote_id=quote_id)
                selected_customer = quote.custid
        
        elif 'finalze_quote' in request.POST:
            quote_id = request.session.get('quote_id')
            if quote_id:
                quote = Quote.objects.get(quote_id=quote_id)
                finalized_status = Quote_status.objects.get(status_id=2)
                quote.status_id = finalized_status  # Change to finalized 
                quote.save()
                
                # Clean up session data
                del request.session['quote_id']
                request.session.modified = True
                
                success = f"Quote {quote.order_number} has been sent"
                
                # Get updated quote items
                quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                notes = Quote_note.objects.filter(quote_id=quote_id)  
                      
    # Load existing quote if it exists in session but wasn't loaded yet
    elif 'quote_id' in request.session and not quote:
        quote_id = request.session.get('quote_id')
        quote = Quote.objects.get(quote_id=quote_id)
        quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
        notes = Quote_note.objects.filter(quote_id=quote_id)
        selected_customer = quote.custid
        
        try:
            # Use a raw SQL query to avoid ORM field naming issues
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT email FROM contact_info WHERE quote_id = %s LIMIT 1",
                    [quote_id]
                )
                result = cursor.fetchone()
                if result:
                    customer_email = result[0]
        except Exception as e:
            print(f"Error retrieving customer email: {str(e)}")

    # Create context to pass to the template
    context = {
        'success': success,
        'customers': customers,
        'selected_customer': selected_customer,
        'customer_email': customer_email,
        'quote': quote,
        'quote_items': quote_items,
        'notes': notes,
        'items': items,
        'customers_filtered': customers_filtered
    }
            
    return render(request, 'locals/create_note.html', context)

def create_note(request):
    """
    Add a note to an existing quote.
    
    Called from the quote creation interface to attach notes to quotes.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Redirect to create_quote
    """ 
    if request.method == 'POST': 
        note_text = request.POST.get('note_text', '')
        quote_id = request.POST.get('quote_id')
        
        if note_text and quote_id:
            quote = Quote.objects.get(quote_id=quote_id)
            note_quote = Quote_note.objects.create(
                quote_id=quote,  # Pass the quote object, not just the ID
                note_text=note_text
            )    
            note_quote.save() 
            
            # Redirect back to create_quote with the same quote_id
            if 'quote_id' not in request.session:
                request.session['quote_id'] = quote_id
                request.session.modified = True
                
            return redirect('create_quote')
            
    # If we get here, something went wrong
    if 'quote_id' in request.session:
        return redirect('create_quote')
        
    # If no quote_id in session, redirect to dashboard
    return redirect('dashboard')

def clear_quote(request):
    """
    Clear current quote from session (development/debug utility).
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Redirect to create_quote
    """
    if 'quote_id' in request.session: 
        del request.session['quote_id']
    return redirect('create_quote')


def add_note(request):
    """
    View and manage notes for finalized quotes.
    
    Allows sales staff to search for finalized quotes and add or remove notes.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Note management page
    """
    quotes = Quote.objects.filter(status_id__status_id=2)  # Only finalized quotes
    selected_quote = None
    search_results = None
    search_performed = False
    search_term = ""
    
    if request.method == 'POST':
        if 'search_quotes' in request.POST:
            user_input = request.POST.get('quote_search', '').strip()
            search_term = user_input  # Store search term to display in the input field
            search_performed = True
            
            if user_input:
                if user_input.isdigit():
                    # Try to match by quote_id, customer ID, or numeric values
                    search_results = Quote.objects.filter(
                        Q(quote_id=user_input) | 
                        Q(custid__custid=user_input) |
                        Q(order_number__icontains=user_input),
                        status_id__status_id=2
                    )
                else:
                    # Search by order number or associate ID for text
                    search_results = Quote.objects.filter(
                        Q(order_number__icontains=user_input) |
                        Q(associate_id__icontains=user_input) |
                        Q(custid__name__icontains=user_input),
                        status_id__status_id=2
                    )
                
        elif 'select_quote' in request.POST:
            selected_quote_id = request.POST.get('selected_quote_id')
            
            if selected_quote_id:
                selected_quote = Quote.objects.filter(quote_id=selected_quote_id).first()
                if selected_quote:
                    request.session['quote_id'] = selected_quote.quote_id
                    request.session.modified = True
            
        # Add a note to the selected quote
        if 'add_note' in request.POST:
            note_text = request.POST.get('note_text', '').strip()
            quote_id = request.session.get('quote_id')
            
            if note_text and quote_id:
                quote = Quote.objects.filter(quote_id=quote_id).first()
                if quote:
                    # Create the note
                    note = Quote_note.objects.create(
                        quote_id=quote,
                        note_text=note_text
                    )
                    note.save() 
                                        
                    selected_quote = Quote.objects.filter(quote_id=quote_id).first()
        
        # Remove a note
        elif 'remove_note' in request.POST:
            note_id = request.POST.get('note_id')
            quote_id = request.session.get('quote_id')
            
            if note_id and quote_id:
                note = Quote_note.objects.filter(note_id=note_id, quote_id__quote_id=quote_id).first()
                if note:
                    note.delete()                    
                    # Refresh the selected quote to get updated notes
                    selected_quote = Quote.objects.filter(quote_id=quote_id).first()
    
        # Return to dashboard
        elif 'quit_note' in request.POST:
            if 'quote_id' in request.session:
                del request.session['quote_id']
            return redirect('add_note')
        
    context = {
        'quotes': quotes,
        'selected_quote': selected_quote,
        'search_results': search_results,
        'search_performed': search_performed,
        'search_term': search_term  
    }
        
    return render(request, 'locals/add_note.html', context)      

# ============================================================================
# HEADQUARTERS VIEWS - Quote Modification and Authorization
# ============================================================================

def modify_quote(request):
    """
    Modify finalized quotes (HQ staff only).
    
    Allows HQ staff to:
    - Search and select finalized quotes
    - Add/remove items
    - Apply discounts
    - Adjust commission rates
    - Authorize quotes for processing
    
    Restricted to HQ and Admin roles.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Quote modification page
    """
    quotes = Quote.objects.filter(status_id__status_id=2)[:20] 
    selected_quote = None
    search_performed = False
    message = None
    quote_items = None
    notes = None
    items = Item.objects.all() 
    has_error = False
    
    emp_id = request.session.get('emp_id')
    quote_id = request.session.get('quote_id')
    try:
        employee = Employee.objects.get(emp_id=emp_id)
        
        # Check if employee has appropriate access
        if employee.position not in [Employee.Role.HQ, Employee.Role.ADMIN]:
            message = "You do not have access to this functionality."
            return render(request, 'locals/modify_quote.html', {
                'message': message
            })
        if request.method == 'POST':
            # Handle search quote                           
            if 'select_quote' in request.POST:
                selected_quote_id = request.POST.get('selected_quote_id')
                if selected_quote_id:
                    selected_quote = Quote.objects.get(quote_id=selected_quote_id)
                    request.session['quote_id'] = selected_quote.quote_id
                    request.session.modified = True
                    quote_items = Quote_line_item.objects.filter(quote_id=selected_quote.quote_id)
                    notes = Quote_note.objects.filter(quote_id=selected_quote.quote_id)  
                    
            elif 'search_quote' in request.POST: 
                    user_input = request.POST.get('quote_search_input',' ')
                    search_performed = True 
                    # order number, assoicate ID , cust_id  
                    if user_input.isdigit():
                        quotes = Quote.objects.filter(Q(custid = user_input)& 
                                                      Q(status_id__status_id=2))
                    else: 
                        quotes = Quote.objects.filter(Q(order_number__icontains = user_input)|
                                                    Q(associate_id__icontains = user_input)& 
                                                    Q(status_id__status_id=2))  
                    
            # Handle add item:
            elif 'add_item' in request.POST: 
                quote_id = request.session.get('quote_id')
                
                if quote_id:
                    part_id = request.POST.get('part_id')
                    quantity = int(request.POST.get('quantity', 1))
                    
                    quote = Quote.objects.get(quote_id=quote_id) 
                    item = Item.objects.get(part_id=part_id)
                    existing_item = Quote_line_item.objects.filter(quote_id=quote_id, part_id=item.part_id).first() 
                    
                    # Handle if the item already exists in the system
                    if existing_item: 
                        existing_item.quantity += quantity
                        existing_item.save() 
                    else:
                        Quote_line_item.objects.create(
                            quote_id=quote,
                            part_id=item,
                            quantity=quantity,
                            unit_price=item.price 
                        )
                        
                    # Recalculate the total amount         
                    quote.amount = recalculate_total_amount(quote_id)
                    quote.save()
                
                # Get updated quote items regardless of whether the operation succeeded
                if quote_id:
                    quote = Quote.objects.get(quote_id=quote_id)
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)
                    selected_quote = quote 
            
            # Handle remove item
            elif 'remove_item' in request.POST:
                quote_id = request.session.get('quote_id')
                item_id = request.POST.get('part_id') 
                quantity = int(request.POST.get('quantity', 1))  
                
                if quote_id and item_id:
                    quote = Quote.objects.get(quote_id=quote_id)
                    
                    # Check if the item exists
                    quote_line_item = Quote_line_item.objects.filter(quote_id=quote_id, part_id=item_id).first()
                    if quote_line_item:
                        if quote_line_item.quantity <= quantity:
                            # Remove the entire line item if quantity is equal or less
                            quote_line_item.delete()
                        else:
                            # Reduce the quantity
                            quote_line_item.quantity -= quantity
                            quote_line_item.save()
                        
                        # Recalculate the total amount in quote
                        quote.amount = recalculate_total_amount(quote_id)
                        quote.save()
                    
                    # Get updated quote items
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)
                    selected_quote = quote
                    quote = quote.quote_id

            # Handle modify the commission 
            elif 'modify_commision' in request.POST: 
                quote_id = request.session.get('quote_id')
                quote = Quote.objects.get(quote_id = quote_id)
                emp_asso_id = quote.associate_id            #Get the employee who creeate the quotes 
                employee = Employee.objects.get(associate_id = emp_asso_id)
                commission_input = request.POST.get('commission_input', '')
                
                #Calculate the commsion
                if commission_input and employee and quote:
                    if Decimal(commission_input) > 0 and  Decimal(commission_input) <= 100:
                        quote.commission = Decimal(commission_input) 
                        if quote.amount > 0: 
                            employee.commission_amount = quote.amount * (Decimal(1.0) - (Decimal(commission_input)/100)) 
                        else:
                            message  = "There was error while trying to modify the commission"
                    else: 
                        message = "Commission must be between 0'%' and 100%"    
                employee.save() 
                quote.save()         
                
                # Retain all information after update
                if quote_id:  
                    quote = Quote.objects.get(quote_id = quote_id)      
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)
                    selected_quote = quote      
            
            # Handle discount
            elif 'modify_discount' in request.POST: 
                quote_id = request.session.get('quote_id')
                quote = Quote.objects.get(quote_id  = quote_id)
                discount_choice = request.POST.get("discount_input", '')
                discount_amount = request.POST.get("discount_amount_input", '')
                
                
                # Calculate the discount 
                if  discount_choice == 'percent': 
                    if Decimal(discount_amount) <= 0 or Decimal(discount_amount) > 100:
                        message = "Discount percent must be between 0 and 100"
                        has_error = True 
                    else:
                        quote.amount = quote.amount * (Decimal(1.0) - (Decimal(discount_amount)/100))
                        
                # Handle fixed amount
                elif discount_choice == 'amount':
                    if Decimal(discount_amount) > quote.amount or Decimal(discount_amount) < 0:
                        message = f"Error for input value"
                        has_error = True
                    else: 
                        quote.amount -= Decimal(discount_amount)
                
                # Handle No discount         
                else: 
                    quote.amount = quote.amount
                
                # Store the discount
                if not has_error:
                    Discount.objects.create(
                        quote_id = quote,
                        discount_type = discount_choice,
                        discount_amount = discount_amount
                    )
                quote.save() 
                
                # Retain all information after update
                if quote_id:  
                    quote = Quote.objects.get(quote_id = quote_id)      
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)
                    selected_quote = quote
              
            # Handle quit 
            elif 'cancel' in request.POST:
                del request.session['quote_id']
                return redirect('modify_quote')

            # Send quote
            elif 'send_quote' in request.POST: 
                emp_id = request.session.get('emp_id')
                quote_id = request.session.get('quote_id')
                employee = Employee.objects.get(emp_id = emp_id)
                quote = Quote.objects.get(quote_id = quote_id)
                # Save the new commions into employee table
                
                quote.status_id = Quote_status.objects.get(status_id = 3)
                auth_order = Authorized_order.objects.create(
                    quote_id = quote,
                    authorized_by = employee.associate_id               
                )
                quote.save() 
                auth_order.save()
                
                del request.session['quote_id']
                return redirect('modify_quote')

            # Handle delete commsion 
            elif 'remove_discount' in request.POST:
                quote_id = request.session.get('quote_id')
                discount_id = request.POST.get('discount_id')
                quote_discount = Discount.objects.get(dis_id  = discount_id)
                quote = Quote.objects.get(quote_id = quote_id)
                
                if quote_id and quote_discount: 
                    if quote_discount.discount_type ==  'amount':
                        quote.amount += Decimal(quote_discount.discount_amount) 
                    elif quote_discount.discount_type == 'percent': 
                        quote.amount = round(Decimal(quote.amount) / (1 - Decimal(quote_discount.discount_amount) / 100), 2)

                quote_discount.delete()
                quote.save()
                
                # Retain all information after update
                if quote_id:  
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)
                    selected_quote = quote
            
            # Handle remove commission     
            elif 'remove_commision' in request.POST: 
                quote_id = request.session.get('quote_id')
                emp_id = request.POST.get('quote_id')
                quote = Quote.objects.get(emp_id = emp_id)
                employee = Employee.objects.get(emp_id = emp_id)
                
                if quote and employee: 
                    employee.commission_amount = Decimal(employee.commission_amount) / (1 - (Decimal(quote.commission)/100))
                
                quote.save()
                employee.save()
                
                # Retain all information after update
                if quote_id:  
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)
                    selected_quote = quote
            
            # Handle if the quote amount is 0
            if quote_id:
                quote = Quote.objects.get(quote_id = quote_id)
                quote.amount - recalculate_total_amount(quote_id) 
                if quote.amount < 0: 
                    Quote_line_item.objects.filter(quote_id = quote_id).delete()
                quote.save()                               
                        
    except Employee.DoesNotExist:
        message = "Invalid employee session. Please log in again."
        return redirect('login')
        
    return render(request, 'locals/modify_quote.html', {
        'quotes': quotes,
        'selected_quote': selected_quote,
        'search_performed': search_performed,
        'message': message,
        'quote_items': quote_items,
        'notes': notes,
        'items': items,
        'discounts': Discount.objects.filter(quote_id=quote_id) if selected_quote else None

    })

def view_quote(request):
    """
    View and manage all quotes (HQ and Admin only).
    
    Provides comprehensive quote viewing and management including:
    - Search quotes
    - View quote details
    - Add/remove notes
    - Delete draft/finalized quotes
    
    Restricted to HQ and Admin roles.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Quote viewing page
    """ 
    quotes = Quote.objects.all()[:20] 
    selected_quote = None
    message = None
    search_performed = False
    quote_items = None
    notes = None
    emp_id = request.session.get('emp_id')
    

    if emp_id:
        employee = Employee.objects.get(emp_id = emp_id)
        
        if employee.position in [Employee.Role.HQ, Employee.Role.ADMIN]:        
            if request.method == 'POST':
                # Handle search quote                           
                if 'select_quote' in request.POST:
                    selected_quote_id = request.POST.get('selected_quote_id')
                    if selected_quote_id:
                        selected_quote = Quote.objects.get(quote_id=selected_quote_id)
                        request.session['quote_id'] = selected_quote.quote_id
                        request.session.modified = True
                        quote_items = Quote_line_item.objects.filter(quote_id=selected_quote.quote_id)
                        notes = Quote_note.objects.filter(quote_id=selected_quote.quote_id)  
                
                # Handle search quote         
                elif 'search_quote' in request.POST: 
                        user_input = request.POST.get('quote_search_input',' ')
                        search_performed = True 
                        # order number, assoicate ID , cust_id  
                        if user_input.isdigit():
                            quotes = Quote.objects.filter(Q(custid = user_input)& 
                                                            Q(status_id__status_id=2))
                        else: 
                            quotes = Quote.objects.filter(Q(order_number__icontains = user_input)|
                                                        Q(associate_id__icontains = user_input)& 
                                                        Q(status_id__status_id=2))  
                            
                # Handle remove quote            
                elif 'remove_quote' in request.POST: 
                    quote_id = request.session.get('quote_id')
                    quote = Quote.objects.get(quote_id = quote_id)
                    
                    # Cancel the draft or finalized order 
                    if quote.status_id.status_id in [1, 2]:                    
                        quote.delete()
                        Quote_line_item.objects.filter(quote_id = quote_id).delete()  
                        Quote_note.objects.filter(quote_id = quote_id).delete()    
                        
                        # Clear the session
                        if quote_id: 
                            del request.session['quote_id']
                    else: 
                        message = "Can not delete this quote!"
                    # Do I need to recalculate the commission 

                    return redirect('view_quote')
                                    
                # Handle a note
                elif 'add_note' in request.POST:
                    note_text = request.POST.get('note_text', '').strip()
                    quote_id = request.session.get('quote_id')
                    
                    if note_text and quote_id:
                        quote = Quote.objects.filter(quote_id=quote_id).first()
                        if quote:
                            # Create the note
                            note = Quote_note.objects.create(
                                quote_id=quote,
                                note_text=note_text
                            )
                            note.save() 
                                                
                            selected_quote = Quote.objects.filter(quote_id=quote_id).first()
                            quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                            notes = Quote_note.objects.filter(quote_id=quote_id)
                
                # Remove a note
                elif 'remove_note' in request.POST:
                    note_id = request.POST.get('note_id')
                    quote_id = request.session.get('quote_id')
                    
                    if note_id and quote_id:
                        note = Quote_note.objects.filter(note_id=note_id, quote_id__quote_id=quote_id).first()
                        if note:
                            note.delete()                    
                            # Refresh the selected quote to get updated notes
                            selected_quote = Quote.objects.get(quote_id=quote_id)
                            quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                            notes = Quote_note.objects.filter(quote_id=quote_id)
        
        else:
            message = "You do not have access to this site!"
            return  redirect('dashboard')
                            
        return render(request, 'locals/view_quotes.html', {
            'quotes': quotes,
            'selected_quote': selected_quote,
            'search_performed': search_performed,
            'message': message,
            'quote_items': quote_items,
            'notes': notes
        })    
           
def process_quote(request):
    """
    Process authorized quotes and submit to external system (HQ only).
    
    Handles:
    - Viewing authorized quotes
    - Applying final discounts
    - Submitting orders to NIU server
    - Crediting commissions to sales associates
    
    Restricted to HQ and Admin roles.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Quote processing page
    """
    quotes = Quote.objects.filter(status_id__status_name='authorized')
    selected_quote = None
    quote_items = None
    notes = None
    search_performed = False
    message = None

    emp_id = request.session.get('emp_id')
    try:
        employee = Employee.objects.get(emp_id=emp_id)
        
        # Check if employee has appropriate access
        if employee.position not in [Employee.Role.HQ, Employee.Role.ADMIN]:
            message = "You do not have access to this functionality."
            return render(request, 'locals/modify_quote.html', {
                'message': message
            })
        
        # Check if all the reuqest method is valid 
        if request.method == 'POST':
            if 'select_quote' in request.POST:
                selected_quote_id = request.POST.get('selected_quote_id')
                selected_quote = Quote.objects.filter(quote_id=selected_quote_id).first()
                if selected_quote:
                    request.session['quote_id'] = selected_quote.quote_id
                    quote_items = Quote_line_item.objects.filter(quote_id=selected_quote.quote_id)
                    notes = Quote_note.objects.filter(quote_id=selected_quote.quote_id)

            # Search for the quote
            elif 'search_quote' in request.POST:
                user_input = request.POST.get('quote_search_input', '').strip()
                search_performed = True
                if user_input:
                    quotes = Quote.objects.filter(
                        Q(order_number__icontains=user_input) |
                        Q(custid__custid__icontains=user_input) |
                        Q(associate_id__icontains=user_input),
                        status_id__status_name='authorized'
                    )

            # Modify the discount for employee
            elif 'modify_discount' in request.POST:
                quote_id = request.session.get('quote_id')
                quote = Quote.objects.get(quote_id=quote_id)
                discount_choice = request.POST.get("discount_input", '')
                discount_amount = request.POST.get("discount_amount_input", '')
                has_error = False

                if discount_choice == 'percent':
                    if Decimal(discount_amount) <= 0 or Decimal(discount_amount) > 100:
                        message = "Discount percent must be between 0 and 100"
                        has_error = True
                    else:
                        quote.amount = quote.amount * (Decimal(1.0) - (Decimal(discount_amount) / 100))
                elif discount_choice == 'amount':
                    if Decimal(discount_amount) > quote.amount or Decimal(discount_amount) < 0:
                        message = "Discount amount must be valid"
                        has_error = True
                    else:
                        quote.amount -= Decimal(discount_amount)
                else:
                    quote.amount = quote.amount

                if not has_error:
                    Discount.objects.create(
                        quote_id=quote,
                        discount_type=discount_choice,
                        discount_amount=discount_amount
                    )
                    quote.save()

                selected_quote = quote
                quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                notes = Quote_note.objects.filter(quote_id=quote_id)
                
            # Process an order 
            elif 'process_order' in request.POST:
                quote_id = request.session.get('quote_id')
                if quote_id:
                    quote = Quote.objects.get(quote_id=quote_id)
                    
                    # First, send to NIU server
                    try:
                        import urllib.request
                        import json
                        
                        data = {
                            "order": quote.order_number,
                            "associate": quote.associate_id,
                            "custid": str(quote.custid.custid),
                            "amount": str(quote.amount)
                        }
                        
                        # Convert data to JSON string
                        data_json = json.dumps(data).encode('utf-8')
                        
                        # Create request object
                        req = urllib.request.Request(
                            'http://blitz.cs.niu.edu/PurchaseOrder/',
                            data=data_json,
                            headers={
                                'Content-Type': 'application/json',
                                'Accept': 'application/json'
                            },
                            method='POST'
                        )
                        
                        # Send request and get response
                        with urllib.request.urlopen(req) as response:
                            response_text = response.read().decode('utf-8')
                            response_data = json.loads(response_text)
                            
                        if 'errors' in response_data:
                            message = f"Error from NIU server: {response_data['errors']}"
                            # Do not continue processing if there's an error
                            selected_quote = quote
                            quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                            notes = Quote_note.objects.filter(quote_id=quote_id)
                            return render(request, 'locals/process_quote.html', {
                                'quotes': quotes,
                                'selected_quote': selected_quote,
                                'quote_items': quote_items,
                                'notes': notes,
                                'search_performed': search_performed,
                                'message': message,
                                'discounts': Discount.objects.filter(quote_id=selected_quote.quote_id) if selected_quote else None
                            })
                        
                        # Store the received data if needed
                        niu_process_date = response_data.get('process_date', '')
                        niu_commission = response_data.get('commission', '')
                        
                        # Now continue with the normal processing
                        quote.status_id = Quote_status.objects.get(status_id=4) #changes status to ordered
                        quote.save()

                        # Get associate
                        associate = Employee.objects.get(associate_id=quote.associate_id)

                        # Calculate new commission amount and credit it
                        commission_percent = Decimal(quote.commission) / 100
                        commission_amt = quote.amount * commission_percent
                        associate.commission_amount += commission_amt
                        associate.save()

                        associate_name = f"{associate.emp_firstname} {associate.emp_lastname}"
                        message = f"Quote has been ordered and submitted to NIU. Process date: {niu_process_date}, NIU Commission: {niu_commission}%. Local commission of ${commission_amt:.2f} has been credited to {associate_name}."

                        del request.session['quote_id']
                        return redirect("process_quote")
                    
                    except urllib.error.URLError as e:
                        message = f"Network error when sending to NIU server: {str(e)}"
                    except json.JSONDecodeError as e:
                        message = f"Invalid response from NIU server: {str(e)}"
                    except Exception as e:
                        message = f"An error occurred while sending to NIU: {str(e)}"
                        
                    selected_quote = quote
                    quote_items = Quote_line_item.objects.filter(quote_id=quote_id)
                    notes = Quote_note.objects.filter(quote_id=quote_id)   
                     
    except Employee.DoesNotExist:
        message = "Invalid employee session. Please log in again."
        return redirect('login')



    return render(request, 'locals/process_quote.html', {
        'quotes': quotes,
        'selected_quote': selected_quote,
        'quote_items': quote_items,
        'notes': notes,
        'search_performed': search_performed,
        'message': message,
        'discounts': Discount.objects.filter(quote_id=selected_quote.quote_id) if selected_quote else None
    })
                
# ============================================================================
# ADMIN VIEWS - Employee and System Management
# ============================================================================

def deactive_user(request):
    """
    Activate or deactivate employee accounts (Admin only).
    
    Allows administrators to:
    - Search employees by various criteria
    - Filter by position
    - Activate/deactivate user accounts
    
    Restricted to Admin role only.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: User management page
    """
    filtered_employee = None
    message = None
    employees = Employee.objects.all()
    user_input = ''
    emp_id = request.session.get('emp_id')  
    
    try:
        user = Employee.objects.get(emp_id=emp_id)  
        
        # Check if the user is admin
        if user.position != Employee.Role.ADMIN:
            message = "You do not have this permission!"
            return redirect('dashboard')
        
        if request.method == 'POST': 
                
            # Filter group based on the position
            if 'filter_position' in request.POST: 
                position = request.POST.get('position')
                if position in [Employee.Role.SALES, Employee.Role.HQ, Employee.Role.ADMIN]:
                    employees = Employee.objects.filter(position=position)
                else:
                    employees = Employee.objects.all()
                
            # Select the user want to remove        
            elif 'search_employee' in request.POST:
                user_input = request.POST.get('user_input','')
                if user_input.isdigit():
                    filtered_employee = Employee.objects.filter(Q(emp_id=user_input))
                else:
                    filtered_employee = Employee.objects.filter(
                        Q(associate_id__icontains=user_input) |
                        Q(emp_firstname__icontains=user_input) |
                        Q(emp_lastname__icontains=user_input)
                    )
                    
            # Confirm deactivate user
            elif 'confirm_deactivate' in request.POST:  
                selected_id = request.POST.get('selected_id')
                selected_employee = Employee.objects.get(emp_id=selected_id)  
                
                if selected_employee: 
                    selected_employee.status = 'INACTIVE'  
                    selected_employee.save()
                    message = f"Employee {selected_employee.associate_id} has been deactivated."
                else: 
                    message = 'Employee not found!'
                    
            # Activate the user 
            elif 'confirm_activate' in request.POST:  
                selected_id = request.POST.get('selected_id')
                selected_employee = Employee.objects.get(emp_id=selected_id)  
                
                if selected_employee: 
                    selected_employee.status = 'ACTIVE' 
                    selected_employee.save()
                    message = f"Employee {selected_employee.associate_id} has been activated."
                else:
                    message = 'Employee not found!'
            
    except Employee.DoesNotExist:   
        message = "Invalid employee session. Please log in again."
        return redirect('login')

    context = {
        'employees': filtered_employee if filtered_employee is not None else employees,
        'message': message
    }
    
    return render(request, 'locals/deactive_user.html', context)     
   
def sign_up(request):
    """
    Employee registration form.
    
    Creates new employee accounts with automatic associate ID generation
    and password hashing.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Sign up page
    """
    message = None
    success = False
    
    if request.method == 'POST':
        form = EmployeeSignUpForm(request.POST)
        if form.is_valid():
            employee = form.save()
            message = f"Employee account created successfully! Associate ID: {employee.associate_id}"
            success = True
            # Reset form after successful submission
            form = EmployeeSignUpForm()
    else:
        form = EmployeeSignUpForm()
    
    return render(request, 'locals/sign_up.html', {
        'form': form,
        'message': message,
        'success': success
    })


def view_report(request):
    """
    Generate employee performance reports.
    
    Provides:
    - Individual employee sales reports
    - Monthly commission tracking
    - Comparative performance charts
    - Sales analytics by employee
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Report page with analytics
    """ 
    employees = Employee.objects.all()
    selected_employee = None
    quotes = None
    chart_data = None
    month = timezone.now().month
    year = timezone.now().year
    total_amount = 0
    total_commission = 0
    selected_month_name = calendar.month_name[month]
    
    if request.method == 'POST':
        # Filter group based on the position
        if 'filter_position' in request.POST: 
            position = request.POST.get('position')
            if position in [Employee.Role.SALES, Employee.Role.HQ, Employee.Role.ADMIN]:
                employees = Employee.objects.filter(position=position)
            else:
                employees = Employee.objects.all()
            
        # Select the user want to view the report      
        elif 'search_employee' in request.POST:
            user_input = request.POST.get('user_input','')
            if user_input.isdigit():
                employees = Employee.objects.filter(Q(emp_id=user_input))
            else:
                employees = Employee.objects.filter(
                    Q(associate_id__icontains=user_input) |
                    Q(emp_firstname__icontains=user_input) |
                    Q(emp_lastname__icontains=user_input))
        
        # Generate report for specific employee
        elif 'generate_report' in request.POST:
            employee_id = request.POST.get('employee_id')
            month = int(request.POST.get('month', timezone.now().month))
            year = int(request.POST.get('year', timezone.now().year))
            selected_month_name = calendar.month_name[month]
            
            if employee_id:
                selected_employee = Employee.objects.get(emp_id=employee_id)
                
                # Get all quotes for the selected employee in the specified month
                start_date = datetime(year, month, 1)
                _, last_day = calendar.monthrange(year, month)
                end_date = datetime(year, month, last_day, 23, 59, 59)
                
                # Only get quotes with status_id=4 (ordered)
                quotes = Quote.objects.filter(
                    associate_id=selected_employee.associate_id,
                    create_date__gte=start_date,
                    create_date__lte=end_date,
                    status_id__status_id=4  # Only show ordered quotes
                ).order_by('-create_date')
                
                # Calculate total amount and commission for the month
                total_amount = Decimal('0.0')
                total_commission = Decimal('0.0')
                
                # Calculate commission amount for each quote
                for quote in quotes:
                    # Calculate commission amount
                    commission_rate = quote.commission / 100
                    quote.commission_amount = quote.amount * commission_rate
                    
                    # Add to totals
                    total_amount += quote.amount
                    total_commission += quote.commission_amount
        
        # Generate chart data for all employees in the month
        elif 'generate_chart' in request.POST:
            month = int(request.POST.get('chart_month', timezone.now().month))
            year = int(request.POST.get('chart_year', timezone.now().year))
            
            start_date = datetime(year, month, 1)
            _, last_day = calendar.monthrange(year, month)
            end_date = datetime(year, month, last_day, 23, 59, 59)
            
            # Get sales data for all employees
            sales_data = []
            
            # Only include sales employees in the chart
            sales_employees = Employee.objects.filter(position=Employee.Role.SALES)
            
            for employee in sales_employees:
                employee_quotes = Quote.objects.filter(
                    associate_id=employee.associate_id,
                    create_date__gte=start_date,
                    create_date__lte=end_date,
                    status_id__status_id=4  # Only include ordered quotes
                )
                
                total_amount = employee_quotes.aggregate(Sum('amount'))['amount__sum'] or 0
                quote_count = employee_quotes.count()
                
                # Calculate total commission
                total_commission = Decimal('0.0')
                for quote in employee_quotes:
                    commission_rate = quote.commission / 100
                    total_commission += quote.amount * commission_rate
                
                sales_data.append({
                    'employee_id': employee.emp_id,
                    'employee_name': f"{employee.emp_firstname} {employee.emp_lastname}",
                    'total_amount': total_amount,
                    'total_commission': total_commission,
                    'quote_count': quote_count,
                })
            
            # Sort by total amount to find best and worst performers
            chart_data = sorted(sales_data, key=lambda x: x['total_amount'], reverse=True)
    
    # Get list of months for dropdown
    months = [(i, calendar.month_name[i]) for i in range(1, 13)]
    
    # Get years (current year and previous year)
    current_year = timezone.now().year
    years = [current_year - 1, current_year, current_year + 1]
    
    context = {
        'employees': employees,
        'selected_employee': selected_employee,
        'quotes': quotes,
        'chart_data': chart_data,
        'months': months,
        'selected_month': month,
        'selected_month_name': selected_month_name,
        'years': years,
        'selected_year': year,
        'total_amount': total_amount,
        'total_commission': total_commission,
    }
    
    return render(request, 'locals/employee_report.html', context)

def input_contact(request):
    """
    Add customer email contact information to a quote.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Redirect to create_quote
    """
    if request.method == 'POST': 
        # Get the quote ID from session
        quote_id = request.session.get('quote_id')
        if not quote_id:
            return redirect('create_quote')
            
        # Get the quote object
        quote = Quote.objects.get(quote_id=quote_id)
        
        # Get the customer from the quote
        customer = quote.custid
        
        # Get the email from the form
        email = request.POST.get('customer_email', '')
        
        if email:
            # Use raw SQL to insert directly into the database
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO contact_info (quote_id, custid, email) VALUES (%s, %s, %s)",
                    [quote.quote_id, customer.custid, email]
                )
                
            # Redirect back to create_quote with success message
            request.session['success_message'] = "Contact email saved successfully!"
            
            return redirect('create_quote')
        
    # If not POST or no email, redirect to create_quote
    return redirect('create_quote')
        
@csrf_exempt
def send_to_niu_server(request):
    """
    Send quote to NIU external server for processing.
    
    Submits quote data to http://blitz.cs.niu.edu/PurchaseOrder/
    and handles the response.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Redirect to create_quote with status message
    """
    if request.method == 'POST':
        quote_id = request.session.get('quote_id')
        if not quote_id:
            messages.error(request, "No active quote found.")
            return redirect('create_quote')

        try:
            import urllib.request
            import json
            
            quote = Quote.objects.get(quote_id=quote_id)
            data = {
                "order": quote.order_number,
                "associate": quote.associate_id,
                "custid": str(quote.custid.custid),
                "amount": str(quote.amount)
            }
            
            # Convert data to JSON string
            data_json = json.dumps(data).encode('utf-8')
            
            # Create request object
            req = urllib.request.Request(
                'http://blitz.cs.niu.edu/PurchaseOrder/',
                data=data_json,
                headers={
                    'Content-Type': 'application/json',
                    'Accept': 'application/json'
                },
                method='POST'
            )
            
            # Send request and get response
            with urllib.request.urlopen(req) as response:
                response_text = response.read().decode('utf-8')
                response_data = json.loads(response_text)
                
            if 'errors' in response_data:
                messages.error(request, f"Error from NIU server: {response_data['errors']}")
            else:
                # Store the response data if needed
                process_date = response_data.get('process_date', '')
                commission = response_data.get('commission', '')
                messages.success(request, f"Order submitted successfully. Process date: {process_date}, Commission: {commission}%")
        
        except Quote.DoesNotExist:
            messages.error(request, "Quote not found.")
        except urllib.error.URLError as e:
            messages.error(request, f"Network error: {str(e)}")
        except json.JSONDecodeError as e:
            messages.error(request, f"Invalid response from server: {str(e)}")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")

    return redirect('create_quote')

def report(request):
    """
    Comprehensive quote reporting with search and sort (Admin only).
    
    Provides sortable, searchable view of all quotes in the system.
    Supports filtering by status, customer, associate, etc.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Report page
    """
    
    #Sorting vars
    sort = request.GET.get('sort', 'create_date')
    sort_direction = request.GET.get('direction', 'down')
    sortpre = '-' if sort_direction == 'down' else ''
    sort_order = f'{sortpre}{sort}'

    #Search Var
    search = request.POST.get('input', '').strip()

    #Table 1 -- all quotes with status of order by default
    quotes = Quote.objects.all().select_related('status_id', 'custid')
    
    #Search bar
    if search:
        quotes = quotes.filter(
            Q(status_id__status_name__icontains=search) |
            Q(order_number__icontains=search) |
            Q(custid__name__icontains=search) |
            Q(associate_id__icontains=search) 
        )


    #Normal Viewing (no search)
    try:
        quotes= quotes.order_by(sort_order)
    except Exception as whoopsies:
        print(f"Invalid Sort {whoopsies}")
        quotes = quotes.order_by("-create_date")
    
    headers = [
    {'col': 'status_id__status_name', 'header': 'Status'},
    {'col': 'order_number', 'header': 'OrderNumber'},
    {'col': 'custid__name', 'header': 'Customer'},
    {'col': 'associate_id', 'header': 'Associate ID'},
    {'col': 'create_date', 'header': 'Date'},
    ]

      
    return render(request, 'locals/report.html', {
        'quotes': quotes,
        'headers': headers,
        'sort': sort,
        'direction': sort_direction,
        'search_filtered' : request.POST.get('select_customer'),
        'search': search
    })

def admin_dash(request):
    """
    Administrator dashboard with system overview.
    
    Displays:
    - Finalized quotes requiring action
    - Active sales employees
    - Commission summaries
    - Sortable data tables
    
    Restricted to Admin role.
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Admin dashboard
    """
    
    #Sorting vars
    sort1 = request.GET.get('sort1', 'associate_id')
    sort2 = request.GET.get('sort2', 'create_date')
    sort_direction = request.GET.get('direction', 'down')
    sortpre1 = '-' if sort_direction == 'down' else ''
    sortpre2 = '-' if sort_direction == 'down' else ''
    sort_order1 = f'{sortpre1}{sort1}'
    sort_order2 = f'{sortpre2}{sort2}'

    #Table 2 -- all employee data with ID set to default
    employees = Employee.objects.filter(status='ACTIVE', position='Sales')

    #Table 1 -- all quotes with status of order by default
    quotes = Quote.objects.select_related('status_id').filter(status_id__status_name='Finalized')

    #Normal Viewing
    try:
        quotes= quotes.order_by(sort_order1)
    except Exception as whoopsies:
        print(f"Invalid Sort {whoopsies}")
        quotes = quotes.order_by("-create_date")
    
    headerstab1 = [
    {'col': 'status_id__status_name', 'header': 'Status'},
    {'col': 'order_number', 'header': 'OrderNumber'},
    {'col': 'custid__name', 'header': 'Customer'},
    {'col': 'associate_id', 'header': 'Associate ID'},
    {'col': 'create_date', 'header': 'Date'},
    ]
    
    #Normal Viewing 
    try:
        employees= employees.order_by(sort_order2)
    except Exception as whoopsies:
        print(f"Invalid Sort {whoopsies}")
        employees = employees.order_by("-associate_id")
    
    headerstab2 = [
    {'col': 'associate_id', 'header': 'Associate ID'},
    {'col': 'emp_firstname', 'header': 'First Name'},
    {'col': 'emp_lastname', 'header': 'Last Name'},
    {'col': 'emp_username', 'header': 'Username'},
    {'col': 'commission_amount', 'header': 'Commission $$$'}
    ]

      
    return render(request, 'locals/admin_dash.html', {
        'quotes': quotes,
        'employees': employees,
        'headerstab1': headerstab1,
        'headerstab2': headerstab2,
        'sort1': sort1,
        'sort2': sort2,
        'direction': sort_direction,

    })

def edit_emp(request, associate_id):
    """
    Edit employee information (Admin only).
    
    Allows updating employee details including password reset.
    
    Args:
        request: HTTP request object
        associate_id: ID of employee to edit
        
    Returns:
        HttpResponse: Employee edit page
    """
    employee = get_object_or_404(Employee, associate_id=associate_id)

    if request.method == 'POST':
        employee.associate_id = request.POST.get('associate_id' or employee.associate_id)
        employee.emp_username = request.POST.get('emp_username' or employee.emp_username)
        
        if request.POST.get('emp_password'):
            new_pass = request.POST.get('emp_password')
            employee.emp_password = make_password(new_pass)

        employee.emp_firstname = request.POST.get('emp_firstname' or employee.emp_firstname)
        employee.emp_lastname = request.POST.get('emp_lastname' or employee.emp_lastname)
        employee.emp_address = request.POST.get('emp_address' or employee.emp_address)

        employee.save()  
        return redirect('manage_emp')      
    
    
    return render(request, 'locals/edit_emp.html', {
        
        'employee': employee
        
    })


def manage_emp(request):
    """
    Manage all sales employees (Admin only).
    
    Provides:
    - Searchable employee list
    - Sortable columns
    - Edit employee functionality
    - Employee information overview
    
    Args:
        request: HTTP request object
        
    Returns:
        HttpResponse: Employee management page
    """
    # Sorting vars
    sort = request.GET.get('sort', 'associate_id')
    sort_direction = request.GET.get('direction', 'down')
    sortpre = '-' if sort_direction == 'down' else ''
    sort_order = f'{sortpre}{sort}'

    #Search Var
    search = request.POST.get('input', '').strip()

    #Table 2 -- all employee data with ID set to default
    employees = Employee.objects.all().filter(position='Sales')
    
    #Search bar
    if search:
        employees = employees.filter(
            Q(associate_id__icontains=search) |
            Q(emp_firstname__icontains=search) |
            Q(emp_lastname__icontains=search) |
            Q(emp_username__icontains=search) |
            Q(emp_password__icontains=search) |
            Q(commission_amount__icontains=search) |
            Q(emp_address__icontains=search) 
        )


    #Normal Viewing (no search)
    try:
        employees= employees.order_by(sort_order)
    except Exception as whoopsies:
        print(f"Invalid Sort {whoopsies}")
        employees = employees.order_by("-associate_id")
    
    headers = [
    {'col': 'associate_id', 'header': 'Associate ID'},
    {'col': 'emp_firstname', 'header': 'First Name'},
    {'col': 'emp_lastname', 'header': 'Last Name'},
    {'col': 'emp_username', 'header': 'Username'},
    {'col': 'emp_password', 'header': 'Password'},
    {'col': 'commission_amount', 'header': 'Commission$'},
    {'col': 'status', 'header': 'Status'},
    {'col': 'emp_address', 'header': 'Address'}
    ]

    if request.method == 'POST' and 'edit_emp' in request.POST:
        spec_emp = request.POST.get('edit_emp')
        if spec_emp:
            return redirect('edit_emp', associate_id=spec_emp)
        
    '''
    if request.method == 'POST' and 'delete_emp' in request.POST:
        spec_emp = request.POST.get('delete_emp')
        if spec_emp:
            employee = Employee.objects.filter(associate_id=spec_emp).first()
            if employee:
                employee.delete()
            return redirect('manage_emp')
            
    '''

      
    return render(request, 'locals/manage_emp.html', {
        'employees': employees,
        'headers': headers,
        'sort': sort,
        'direction': sort_direction,
        'search_filtered' : request.POST.get('searchbutt'),
        'search': search
    })

