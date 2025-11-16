from django.contrib import admin
from django.urls import path
from django.shortcuts import redirect, render
from pullers.firebase_config import db_firestore, db_realtime
from firebase_admin import firestore as fs

class FirebaseAdmin(admin.ModelAdmin):
    change_list_template = "pullers/firebase_admin_dashboard.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('accept/<str:ride_id>/', self.admin_site.admin_view(self.accept_ride), name='firebase_accept'),
            path('pickup/<str:ride_id>/', self.admin_site.admin_view(self.pickup_ride), name='firebase_pickup'),
            path('complete/<str:ride_id>/', self.admin_site.admin_view(self.complete_ride), name='firebase_complete'),
        ]
        return custom_urls + urls

    def changelist_view(self, request, extra_context=None):
        # Get pullers
        pullers = [p.to_dict() for p in db_firestore.collection("pullers").get()]

        # Get rides
        rides = db_realtime.get().val() or {}

        extra_context = extra_context or {}
        extra_context['pullers'] = pullers
        extra_context['rides'] = rides
        return super().changelist_view(request, extra_context=extra_context)

    # ---- Actions ----
    def accept_ride(self, request, ride_id):
        puller_id = request.GET.get("puller_id")
        db_realtime.child("rides").child(ride_id).update({
            "status": "accepted",
            "puller_id": puller_id
        })
        return redirect("/admin/pullers/firebaseadmin/")

    def pickup_ride(self, request, ride_id):
        db_realtime.child("rides").child(ride_id).update({
            "status": "picked_up"
        })
        return redirect("/admin/pullers/firebaseadmin/")

    def complete_ride(self, request, ride_id):
        puller_id = request.GET.get("puller_id")
        db_realtime.child("rides").child(ride_id).update({"status": "completed"})

        # Update puller's history and points
        puller_ref = db_firestore.collection("pullers").document(puller_id)
        puller_ref.update({"history": fs.ArrayUnion([ride_id])})
        puller_doc = puller_ref.get().to_dict()
        puller_ref.update({"points": puller_doc.get("points", 0) + 10})

        return redirect("/admin/pullers/firebaseadmin/")

# Register dummy model to use this admin
admin.site.register([], FirebaseAdmin)
