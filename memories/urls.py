from django.urls import path

from . import views

app_name = "memories"

urlpatterns = [
    path("", views.splash, name="splash"),
    path("unlock/", views.gate, name="gate"),
    path("home/", views.home, name="home"),
    path("letters/write/", views.write_letter, name="write_letter"),
    path("memories/", views.our_memories, name="our_memories"),
    path("memories/add/", views.add_memory, name="add_memory"),
    path("memories/photo/<int:photo_id>/", views.memory_photo, name="memory_photo"),
    path("letters/photo/<int:letter_id>/", views.letter_attachment, name="letter_attachment"),
]
