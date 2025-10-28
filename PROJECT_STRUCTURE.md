# Project Structure Guide

## Active Application Folder

**USE THIS FOLDER:** `Final_locals/`

This is the current, active application directory that contains all the working code.

## Deprecated Folders (Safe to Remove)

The following folders are old versions from development and can be safely deleted:

1. **`locals/`** - Original development version
2. **`newLocal/`** - Intermediate version during team collaboration

⚠️ **Important**: Make sure you're using `Final_locals` in your Django settings before removing these folders.

## Correct Django Configuration

Ensure your `quote/settings.py` has:

```python
INSTALLED_APPS = [
    # ... other apps ...
    'locals',  # This references Final_locals app
]
```

And in your main `quote/urls.py`:

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('locals.urls'))  # This includes Final_locals/urls.py
]
```

## Cleaning Up

To clean up the project:

1. **Verify your app works** with the current structure
2. **Backup your project** (just in case)
3. **Delete the old folders**:
   ```bash
   rm -rf quoteSystem-main/locals
   rm -rf quoteSystem-main/newLocal
   ```

## Proper Project Structure

After cleanup, your structure should be:

```
quoteSystem-main/
├── Final_locals/          # Main application (referenced as 'locals')
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   ├── Templates/
│   │   └── locals/
│   └── templatetags/
├── quote/                 # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── database/             # Database scripts
├── requirements.txt      # Python dependencies
├── .gitignore           # Git ignore rules
├── README.md            # Main documentation
└── manage.py            # Django management script
```

## Why "Final_locals" is named "locals" in Django

Django recognizes the app by the name in its `apps.py` file. In `Final_locals/apps.py`:

```python
class LocalsConfig(AppConfig):
    name = 'locals'  # This is the app name Django uses
```

This is why you install it as `'locals'` in `INSTALLED_APPS` even though the folder is named `Final_locals`.

