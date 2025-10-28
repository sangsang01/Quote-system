"""
Django models for the Quote Management System.

This module defines the database models for managing employees, customers,
quotes, items, and related entities in the quote management system.
"""

from django.db import models


class Employee(models.Model):
    """
    Employee model representing system users with different roles.
    
    Roles include Sales staff, Headquarters personnel, and Administrators.
    Each employee has authentication credentials and tracks commission earnings.
    """ 
    class Role(models.TextChoices): 
        SALES = 'Sales'
        HQ = 'Headquater'
        ADMIN =  'Admin'
    
    emp_id = models.AutoField(primary_key= True)
    emp_username =  models.CharField(max_length= 255, unique= True)
    associate_id = models.CharField(max_length= 255, unique= True)
    emp_password = models.CharField(max_length= 255)
    emp_firstname = models.CharField(max_length= 128)
    emp_lastname = models.CharField(max_length= 128)
    position = models.CharField(max_length= 255, choices= Role.choices)
    commission_amount = models.DecimalField(max_digits= 10, decimal_places= 2, default= 0.0)    
    status = models.CharField(max_length= 10)
    emp_address = models.CharField(max_length=255)
    
    class Meta: 
        db_table = 'employees'
        managed = False
    
    def __str__(self):
        return f"{self.emp_firstname} {self.emp_lastname} ({self.associate_id})"


class Customer(models.Model):
    """
    Customer model representing clients who receive quotes.
    
    Stores customer contact information and address details.
    """ 
    custid = models.AutoField(primary_key= True)
    name = models.CharField(max_length= 255)
    city = models.CharField(max_length= 255)
    street = models.CharField(max_length= 255)
    contact = models.CharField(max_length= 255)
    
    class Meta: 
        db_table = 'customers'
        managed = False
    
    def __str__(self):
        return f"{self.name} - {self.city}"


class Item(models.Model):
    """
    Item (Part) model representing products available for sale.
    
    Contains product details including description, pricing, and weight.
    """
    part_id = models.AutoField(primary_key= True)
    description = models.TextField()
    price = models.DecimalField(max_digits= 10, decimal_places= 2)
    weight = models.DecimalField(max_digits= 10, decimal_places= 2)
    pictureURL = models.CharField(max_length= 255)
    
    class Meta:
        db_table = 'parts'
        managed = False
    
    def __str__(self):
        return f"Part {self.part_id}: {self.description[:50]}"


class Quote(models.Model):
    """
    Quote model representing a sales quote.
    
    Tracks quote lifecycle from draft through finalized, authorized, to ordered.
    Links to customer, employee, and contains line items.
    """
    quote_id = models.AutoField(primary_key= True)
    order_number = models.CharField(max_length = 10, unique= True)
    custid = models.ForeignKey('Customer', on_delete= models.CASCADE, db_column= 'custid')
    associate_id = models.CharField(max_length=10, db_column='associate_id')
    status_id = models.ForeignKey('Quote_status', on_delete= models.CASCADE, db_column= 'status_id')
    amount = models.DecimalField(max_digits= 10, decimal_places= 2)
    create_date = models.DateTimeField(auto_now = True)
    commission = models.DecimalField(max_digits=5, decimal_places=2)
    
    class Meta:
        managed = False 
        db_table = 'quote'
    
    def __str__(self):
        return f"Quote {self.order_number} - {self.custid.name}"


class Quote_line_item(models.Model):
    """
    Quote Line Item model representing individual products in a quote.
    
    Each line item contains quantity and pricing information for a specific part.
    """
    line_id = models.AutoField(primary_key = True)
    quote_id =  models.ForeignKey('Quote', on_delete= models.CASCADE, db_column = 'quote_id')
    part_id = models.ForeignKey('Item', on_delete= models.CASCADE, db_column= 'part_id')
    quantity = models.IntegerField(default=1)
    unit_price = models.DecimalField(max_digits= 10, decimal_places= 2)
    
    class Meta:
        db_table = 'quote_line_item'  
        managed = False
     
    def calculate_final_price(self):
        """Calculate the total price for this line item (unit price × quantity)."""
        return self.unit_price * self.quantity
    
    def __str__(self):
        return f"Line {self.line_id}: {self.part_id.description[:30]} x{self.quantity}"


class Quote_note(models.Model):
    """
    Quote Note model for attaching notes to quotes.
    
    Allows employees to add comments and communication to quotes.
    """
    note_id = models.AutoField(primary_key= True)
    quote_id = models.ForeignKey('Quote', on_delete= models.CASCADE, db_column= 'quote_id')
    note_text = models.TextField()
    created_at = models.DateTimeField(auto_now = True)
     
    class Meta: 
        managed = False
        db_table = 'quote_note'
    
    def __str__(self):
        return f"Note {self.note_id} for Quote {self.quote_id.order_number}"


class Quote_status(models.Model):
    """
    Quote Status model defining workflow states.
    
    Statuses: Draft, Finalized, Authorized, Ordered
    """
    status_id = models.AutoField(primary_key= True)
    status_name = models.CharField(max_length=50, unique= True)
    
    class Meta: 
        managed = False
        db_table = 'quote_status'
    
    def __str__(self):
        return self.status_name


class Authorized_order(models.Model):
    """
    Authorized Order model tracking HQ authorization of quotes.
    
    Records when and by whom a quote was authorized for processing.
    """
    fo_id = models.AutoField(primary_key= True)
    quote_id = models.ForeignKey('Quote', on_delete= models.CASCADE, db_column= 'quote_id')
    authorized_by = models.CharField(max_length=255, db_column='authorized_by')
    finalized_at = models.DateTimeField(auto_now= True)
    
    class Meta:
        managed = False
        db_table = 'athorized_orders'
    
    def __str__(self):
        return f"Authorization {self.fo_id} for {self.quote_id.order_number}"


class Discount(models.Model):
    """
    Discount model for applying discounts to quotes.
    
    Supports percentage-based and fixed-amount discounts.
    """
    dis_id = models.AutoField(primary_key= True)
    quote_id = models.ForeignKey('Quote', on_delete= models.CASCADE, db_column= 'quote_id')
    discount_type = models.CharField(max_length= 10, default= 'fixed')
    discount_amount = models.DecimalField(max_digits= 5, decimal_places= 2, default= 0.0)
    applied_date = models.DateTimeField(auto_now= True)
    
    class Meta:
        managed = False
        db_table = 'discount'
    
    def __str__(self):
        return f"{self.discount_type} discount of {self.discount_amount} on {self.quote_id.order_number}"


class Contact(models.Model):
    """
    Contact model for storing customer email information associated with quotes.
    """
    contact_id = models.AutoField(primary_key= True)
    quote_id = models.ForeignKey('Quote', on_delete= models.CASCADE, db_column= 'quote_id')
    custid = models.ForeignKey('Customer', on_delete= models.CASCADE, related_name= 'contact_entries')
    email = models.EmailField()
     
    class Meta: 
        managed = False
        db_table = 'contact_info'
    
    def __str__(self):
        return f"{self.email} for {self.custid.name}"