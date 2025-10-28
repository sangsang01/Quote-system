"""
Forms for the Quote Management System.

This module contains form definitions for employee registration and other
data input needs in the application.
"""

from django import forms
from django.contrib.auth.hashers import make_password
from .models import Employee


class EmployeeSignUpForm(forms.ModelForm):
    """
    Form for creating new employee accounts.
    
    Handles employee registration with automatic associate ID generation
    and password hashing. Provides Bootstrap-styled form fields.
    """
    emp_password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Password'
        }))
    emp_username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Username'
        }))
    emp_firstname = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'First Name'
        }))
    emp_lastname = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Last Name'
        }))
    emp_address = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Address'
        }))
    
    class Meta:
        model = Employee
        fields = ['emp_username', 'emp_password', 'emp_firstname', 'emp_lastname', 'position', 'emp_address']
        widgets = {
            'position': forms.Select(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        """
        Save employee with hashed password and auto-generated associate ID.
        
        Args:
            commit: Whether to save to database immediately
            
        Returns:
            Employee: The created employee instance
        """
        employee = super().save(commit=False)
        
        # Hash the password for security
        employee.emp_password = make_password(self.cleaned_data['emp_password'])
        employee.status = "ACTIVE"
        
        # Generate associate ID based on position if not already set
        if not hasattr(employee, 'associate_id') or not employee.associate_id:
            position = self.cleaned_data['position']
            employee.associate_id = self.generate_associate_id(position)
            
        if commit:
            employee.save()
        return employee
    
    def generate_associate_id(self, position):
        """
        Generate a unique associate ID based on employee position.
        
        Format: [Position Letter][4-digit number]
        Examples: S0001 (Sales), H0001 (HQ), A0001 (Admin)
        
        Args:
            position: Employee position string
            
        Returns:
            str: Generated associate ID
        """
        # Map positions to their prefix letters
        position_map = {
            'Sales': 'S',
            'Headquater': 'H',
            'Admin': 'A'
        }
        
        # Default to 'E' for employee if position is not in the map
        prefix = position_map.get(position, 'E')
        
        # Count existing employees with this prefix to determine the next number
        from .models import Employee
        existing_ids = Employee.objects.filter(associate_id__startswith=prefix).count()
        
        # Format: [Prefix][4-digit number]
        return f"{prefix}{(existing_ids + 1):04d}"