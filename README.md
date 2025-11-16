# Puller Registration & Admin Panel (Firebase CRUD + Django)

This README will guide you to fully run this project on any system. Follow each step carefully.

---

## ✅ **Project Overview**
This project includes:
- Firebase **Realtime Database** CRUD operations
- Firebase **Authentication** (Admin Login)
- Django backend + HTML templates
- Admin Dashboard (View Riders, Send Notifications, Logout)
- User Login/Registration UI

---

# ✅ **1. Requirements**
Install the following before running the project:

### **Software Needed**
- Python 3.10+  
- pip (Python package manager)  
- Firebase account

### **Python Libraries**
Install all required libraries using:
```
pip install -r requirements.txt
```

If `requirements.txt` is missing, here are the packages:
```
django
djangorestframework
firebase-admin
pyrebase4
gunicorn
requests
```

---

# ✅ **2. Firebase Setup**
Login to Firebase Console and create a new project.

## **(A) Enable Authentication**
1. Go to **Build → Authentication**
2. Enable **Email/Password** Sign-in

## **(B) Create Realtime Database**
1. Go to **Build → Realtime Database**
2. Select **Create Database** (start in test mode)
3. Your nodes will look like:
```
pullers/
   uniqueId/
       name: ""
       location: ""
       history: []
```

## **(C) Download Admin SDK**
1. Go to **Project Settings → Service Accounts**
2. Click **Generate new private key**
3. Save file as:
```
/serviceAccountKey.json
```

Move this file inside your Django project root.

---

# ✅ **3. Project Setup**

## **(A) Clone or Copy the Project**
```
git clone <your-repo-link>
cd project-folder
```

## **(B) Create Virtual Environment**
```
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
```

## **(C) Install Dependencies**
```
pip install -r requirements.txt
```

## **(D) Add Firebase Config**
Inside your Django project folder, create file:
```
firebaseConfig.py
```
Paste Firebase Web API config:
```
firebaseConfig = {
    "apiKey": "",
    "authDomain": "",
    "databaseURL": "",
    "projectId": "",
    "storageBucket": "",
    "messagingSenderId": "",
    "appId": ""
}
```

---

# ✅ **4. Running the Project**

## **Step 1: Run Django Server**
```
python manage.py runserver
```

### Now open browser:
```
http://127.0.0.1:8000/
```

---

# ✅ **5. Login Credentials**
Admin can be created directly in Firebase Authentication.

### **To access Admin Panel:**
```
http://127.0.0.1:8000/adminpanel/
```

---

# ✅ **6. Folder Structure**
```
project/
│── firebaseConfig.py
│── serviceAccountKey.json
│── manage.py
│
├── templates/
│   ├── login.html
│   ├── adminpanel.html
│   ├── dashboard.html
│
├── app/
    ├── views.py
    ├── urls.py
    ├── models.py
    └── admin.py
```

---

# ✅ **7. Common Errors & Fixes**

### **❌ No module named firebase_admin**
```
pip install firebase-admin
```

### **❌ Authentication not working**
Check API key & Auth domain in firebaseConfig.py.

### **❌ Realtime DB data not showing**
Check database rules:
```
{
  "rules": {
    ".read": true,
    ".write": true
  }
}
```

---

# 🎉 **Project Successfully Installed!**
Now your full Firebase + Django CRUD admin panel is ready to use.

If you want, I can also generate:
- Full documentation PDF
- System diagram
- ER diagram
- Video tutorial

