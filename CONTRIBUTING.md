# Contributing to Quote Management System

Thank you for your interest in contributing to this project! This document provides guidelines and best practices for contributing.

## Code of Conduct

- Be respectful and inclusive
- Write clean, maintainable code
- Document your changes
- Test thoroughly before submitting

## Development Setup

### 1. Fork and Clone

```bash
git clone https://github.com/yourusername/quoteSystem.git
cd quoteSystem
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Database

Follow the instructions in README.md to set up your MySQL database.

## Coding Standards

### Python Style Guide

We follow PEP 8 guidelines with some project-specific conventions:

#### Naming Conventions

- **Variables and functions**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `UPPER_CASE`
- **Private methods**: `_leading_underscore`

#### Code Formatting

```python
# Good
def calculate_commission(quote_amount, rate):
    """Calculate commission based on quote amount and rate."""
    return quote_amount * (rate / 100)

# Bad
def calcComm(amt,r):
    return amt*(r/100)
```

### Django Best Practices

1. **Models**
   - Add docstrings to all model classes
   - Include `__str__` methods
   - Use descriptive field names

2. **Views**
   - Add docstrings explaining purpose and parameters
   - Handle errors gracefully
   - Use appropriate HTTP status codes

3. **Templates**
   - Use template inheritance
   - Keep logic minimal in templates
   - Use meaningful variable names

### Documentation

- Add docstrings to all functions and classes
- Update README.md for new features
- Comment complex logic

Example docstring format:

```python
def process_quote(request):
    """
    Process authorized quotes and submit to external system.
    
    This view handles the final processing of quotes that have been
    authorized by HQ staff. It submits the order to the NIU server
    and credits commissions to the sales associate.
    
    Args:
        request (HttpRequest): The HTTP request object
        
    Returns:
        HttpResponse: The quote processing page
        
    Raises:
        Employee.DoesNotExist: If employee session is invalid
    """
```

## Git Workflow

### Branch Naming

- Feature: `feature/description`
- Bug fix: `bugfix/description`
- Hot fix: `hotfix/description`

Example: `feature/add-discount-management`

### Commit Messages

Follow the conventional commits format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Code style changes (formatting, no logic change)
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance tasks

Examples:

```bash
git commit -m "feat(quotes): add bulk discount feature"
git commit -m "fix(auth): resolve session timeout issue"
git commit -m "docs(readme): update installation instructions"
```

### Pull Request Process

1. **Create a branch**
   ```bash
   git checkout -b feature/my-new-feature
   ```

2. **Make your changes**
   - Write clean, documented code
   - Follow coding standards
   - Add tests if applicable

3. **Test your changes**
   ```bash
   python manage.py test
   ```

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add my new feature"
   ```

5. **Push to your fork**
   ```bash
   git push origin feature/my-new-feature
   ```

6. **Create Pull Request**
   - Provide clear description
   - Reference related issues
   - Include screenshots if UI changes

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe testing performed

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests added/updated
```

## Testing

### Running Tests

```bash
python manage.py test
```

### Writing Tests

Create tests in `Final_locals/tests.py`:

```python
from django.test import TestCase
from .models import Employee

class EmployeeTestCase(TestCase):
    def setUp(self):
        Employee.objects.create(
            emp_username="testuser",
            emp_password="hashed_password",
            emp_firstname="John",
            emp_lastname="Doe",
            position="Sales",
            associate_id="S0001"
        )
    
    def test_employee_creation(self):
        """Test that employee is created correctly"""
        employee = Employee.objects.get(emp_username="testuser")
        self.assertEqual(employee.emp_firstname, "John")
```

## Database Migrations

### Creating Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Migration Best Practices

- One logical change per migration
- Test migrations on development database first
- Never edit migration files directly after they're created
- Keep migrations backward compatible when possible

## Code Review Guidelines

### For Authors

- Keep changes focused and atomic
- Write clear commit messages
- Respond to feedback promptly
- Update based on suggestions

### For Reviewers

- Be constructive and respectful
- Check for code quality and standards
- Verify tests are included
- Look for potential security issues

## Feature Development Process

1. **Discuss** - Open an issue to discuss major changes
2. **Design** - Plan the implementation approach
3. **Implement** - Write code following guidelines
4. **Test** - Thoroughly test functionality
5. **Document** - Update relevant documentation
6. **Review** - Submit for code review
7. **Deploy** - Merge after approval

## Common Tasks

### Adding a New Model

1. Define model in `models.py`
2. Add docstring and `__str__` method
3. Create and run migrations
4. Register in `admin.py` if needed
5. Add tests

### Adding a New View

1. Define view function in `views.py`
2. Add docstring
3. Create URL pattern in `urls.py`
4. Create template
5. Add permission checks if needed
6. Test functionality

### Updating the Database Schema

1. Modify model in `models.py`
2. Create migration: `python manage.py makemigrations`
3. Review migration file
4. Apply migration: `python manage.py migrate`
5. Update `database/scheme_script.txt` for new installs
6. Test on development database

## Security Considerations

- Never commit sensitive data (passwords, keys)
- Use environment variables for configuration
- Sanitize user input
- Implement proper authentication checks
- Follow Django security best practices

## Need Help?

- Check existing issues and pull requests
- Read the documentation
- Ask questions in discussions
- Contact the maintainers

## Recognition

Contributors will be recognized in:
- README.md contributors section
- Release notes
- Project documentation

Thank you for contributing to the Quote Management System!

