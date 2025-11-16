from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from .firebase_config import db_firestore, db_realtime
from firebase_admin import firestore as fs
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.csrf import csrf_exempt



# Only superuser access
def superuser_required(view_func):
    return user_passes_test(
        lambda u: u.is_active and u.is_superuser,
        login_url='/admin/login/'
    )(view_func)

@superuser_required
def admin_dashboard(request):
    # Only allow superuser
    if not request.user.is_superuser:
        return redirect('login')

    # Fetch pullers from Firestore
    pullers_ref = db_firestore.collection('pullers')
    pullers_docs = pullers_ref.stream()
    pullers = []
    for doc in pullers_docs:
        data = doc.to_dict()
        pullers.append({
            'id': doc.id,
            'name': data.get('name'),
            'mobile': data.get('mobile'),
            'points': data.get('points', 0),
            'history': data.get('history', [])
        })

    # Fetch rides from Realtime Database
    rides_raw = db_realtime.child("rides").get().val()
    rides = []
    if rides_raw:
        for ride_id, ride in rides_raw.items():
            # get puller name if assigned
            puller_name = ""
            if 'puller_id' in ride and ride['puller_id']:
                puller_doc = db_firestore.collection('pullers').document(ride['puller_id']).get()
                if puller_doc.exists:
                    puller_name = puller_doc.to_dict().get('name', '')
            rides.append({
                'id': ride_id,
                'booth': ride.get('booth_id', ''),
                'destination': ride.get('destination', ''),
                'status': ride.get('status', 'pending'),
                'puller_name': puller_name
            })

    return render(request, "admin_dashboard.html", {"pullers": pullers, "rides": rides})

@superuser_required
def remove_puller(request, puller_id):
    db_firestore.collection("pullers").document(puller_id).delete()
    return redirect('admin_dashboard')

@superuser_required
def update_ride(request, ride_id, status):
    db_realtime.child("rides").child(ride_id).update({"status": status})
    return redirect('admin_dashboard')

# ------------------ REGISTER ------------------
def register(request):
    if request.method == "POST":
        name = request.POST.get("name")
        password = request.POST.get("password")
        mobile = request.POST.get("mobile")

        users_ref = db_firestore.collection('pullers')
        query = users_ref.where('name', '==', name).get()
        if query:
            messages.error(request, "Puller already exists")
            return redirect('register')

        users_ref.add({
            "name": name,
            "password": password,
            "mobile": mobile,
            "points": 0,
            "location": {"lat": 0, "lon": 0},
            "history": []
        })

        messages.success(request, "Registered successfully")
        return redirect('login')

    return render(request, "register.html")


# ------------------ LOGIN ------------------
def login(request):
    if request.method == "POST":
        name = request.POST.get("name")
        password = request.POST.get("password")

        users_ref = db_firestore.collection('pullers')
        query = users_ref.where('name', '==', name).where('password', '==', password).get()

        if not query:
            messages.error(request, "Invalid credentials")
            return redirect('login')

        # Save session
        request.session['puller_id'] = query[0].id
        request.session['puller_name'] = query[0].to_dict()['name']

        return redirect('dashboard')

    return render(request, "login.html")



# ------------------ DASHBOARD ------------------
def dashboard(request):
    if 'puller_id' not in request.session:
        return redirect('login')

    puller_id = request.session.get('puller_id')
    puller_doc = db_firestore.collection("pullers").document(puller_id).get().to_dict()
    puller_name = puller_doc.get('name')
    points = puller_doc.get('points', 0)

    return render(request, "dashboard.html", {
        "puller_name": puller_name,
        "points": points
    })


# ------------------ AJAX: Fetch rides ------------------
def dashboard_data(request):
    if 'puller_id' not in request.session:
        return JsonResponse({}, status=403)
    
    puller_id = request.session.get('puller_id')
    rides = db_realtime.child("rides").get().val()
    filtered_rides = {}

    if rides:
        for k, v in rides.items():
            # Show only unaccepted rides or rides accepted by this puller
            if v['status'] == 'requested' or (v.get('puller_id') == puller_id and v['status'] in ['accepted', 'picked_up']):
                filtered_rides[k] = v
    return JsonResponse(filtered_rides)


# ------------------ ACCEPT / REJECT ------------------
@csrf_exempt
def accept_ride(request, ride_id):
    puller_id = request.session.get('puller_id')
    db_realtime.child("rides").child(ride_id).update({
        "status": "accepted",
        "puller_id": puller_id
    })
    return JsonResponse({"success": True})


@csrf_exempt
def reject_ride(request, ride_id):
    db_realtime.child("rides").child(ride_id).update({"status": "requested", "puller_id": ""})
    return JsonResponse({"success": True})


# ------------------ PICKUP / COMPLETE ------------------
@csrf_exempt
def pickup(request, ride_id):
    db_realtime.child("rides").child(ride_id).update({"status": "picked_up"})
    return JsonResponse({"success": True})

@csrf_exempt
def complete_ride(request, ride_id):
    puller_id = request.session.get('puller_id')
    
    # 1. Update ride status in Realtime DB
    db_realtime.child("rides").child(ride_id).update({"status": "completed"})

    # 2. Add ride to puller's history in Firestore
    puller_ref = db_firestore.collection("pullers").document(puller_id)
    puller_ref.update({"history": fs.ArrayUnion([ride_id])})

    # 3. Add points to puller
    puller_doc = puller_ref.get().to_dict()
    current_points = puller_doc.get("points", 0)
    new_points = current_points + 10
    puller_ref.update({"points": new_points})

    # 4. Return updated points for frontend
    return JsonResponse({"success": True, "points": new_points})



# ------------------ LOGOUT ------------------
def logout_view(request):
    request.session.flush()
    return redirect('login')

def history(request):
    puller_id = request.session.get('puller_id')
    user_doc = db_firestore.collection("pullers").document(puller_id).get()
    history_ids = user_doc.to_dict().get("history", [])
    history_data = []
    for ride_id in history_ids:
        ride = db_realtime.child("rides").child(ride_id).get().val()
        if ride:
            history_data.append(ride)
    return render(request, "history.html", {"history": history_data})