# Changelog

All notable changes to the Quote Management System will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024

### Added
- Initial release of Quote Management System
- User authentication and role-based access control
- Three user roles: Sales, Headquarters, and Admin
- Quote creation and management workflow
- Customer database integration
- Product catalog management
- Quote line items with quantity and pricing
- Note system for quote communication
- Discount management (percentage and fixed amount)
- Commission calculation and tracking
- HQ authorization workflow
- External order processing via NIU server integration
- Employee management system
- Comprehensive reporting system
- Monthly sales reports
- Employee performance analytics
- Admin dashboard with system overview
- Sortable and searchable data tables

### Features by Role

#### Sales Staff
- Create quotes for customers
- Search and select customers
- Add products to quotes
- Manage quote line items
- Add notes to quotes
- Finalize quotes for HQ review

#### Headquarters Staff
- Review finalized quotes
- Modify quote items
- Apply discounts
- Adjust commission rates
- Authorize quotes for processing
- Process orders to external system
- View all quotes in the system

#### Administrators
- All Sales and HQ capabilities
- Create and manage employee accounts
- Activate/deactivate users
- Generate performance reports
- View commission summaries
- System-wide analytics
- Employee information management

### Technical Features
- Django 5.1.6 framework
- MySQL database backend
- Session-based authentication
- CSRF protection
- Password hashing with Django's hashers
- RESTful external API integration
- Responsive web interface
- Bootstrap-styled forms

### Database Schema
- Employees table with role-based fields
- Customers table for client management
- Parts table for product catalog
- Quote table for quote headers
- Quote_line_item for quote details
- Quote_note for communication
- Quote_status for workflow states
- Discount table for discount tracking
- Authorized_orders for HQ approvals
- Contact_info for customer emails

### Security
- Password hashing
- Session management
- Role-based access control
- CSRF token validation
- SQL injection protection via Django ORM

### Documentation
- Comprehensive README
- Installation guide
- Deployment guide
- Contributing guidelines
- Project structure documentation
- API integration documentation

## [Future Versions]

### Planned Features
- Email notifications for quote status changes
- PDF quote generation
- Advanced search and filtering
- Dashboard charts and graphs
- Customer portal
- Mobile responsive improvements
- API endpoints for external integrations
- Automated backup system
- Multi-language support

### Under Consideration
- Quote versioning
- Quote templates
- Bulk operations
- Advanced reporting features
- Integration with accounting software
- Inventory management
- Shipping integration

---

## Version History Format

### [Version] - Date

#### Added
- New features

#### Changed
- Changes in existing functionality

#### Deprecated
- Soon-to-be removed features

#### Removed
- Removed features

#### Fixed
- Bug fixes

#### Security
- Security updates

