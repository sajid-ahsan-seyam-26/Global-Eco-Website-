<img width="1817" height="770" alt="Image" src="https://github.com/user-attachments/assets/19f02bd5-db5b-4c16-8ba3-e9a62a3e6fb7" />


# Green Health Global (GHG Foundation) — Professional Flask Website

This website was rebuilt using the official information, logo, activity photos, posters, brochures and publication visuals provided in the Arif vai archive. The content is in English and organized for a professional client handover.

## Included Pages

- Home
- About
- Programs
- Flagship Project: Urban Green Power Bangladesh (UGPB)
- Activities
- Gallery
- Magazine & Publications
- Contact
- Join Us / Volunteer
- Support Programs pledge form
- Admin dashboard

## Tech Stack

- Python Flask
- SQLite
- HTML5, CSS3, JavaScript
- Responsive design
- Admin panel for programs, articles, submissions and settings

## Default Admin Login

Username: `admin`  
Password: `GreenHealth@2026`

Change this password before handing over or publishing.

## Run Locally

```bash
cd green_health_global_ghg_foundation
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open: `http://127.0.0.1:5000`

Admin: `http://127.0.0.1:5000/admin/login`

## Important Handover Notes

1. The actual logo from the supplied archive is used throughout the website.
2. All supplied photos/posters/brochure/publication images are included under `static/img/official/` and shown in the Gallery.
3. No Bangla website text has been added. Some supplied image files may contain embedded text because they are original visual materials.
4. Add verified registration details, bank/MFS details and donation policy before taking public donations.
5. Change the default secret key and admin password before production deployment.
