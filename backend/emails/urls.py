from django.urls import path

from .views import (
    EmailPreferencesView,
    MyEmailPreferencesView,
    ResendWebhookView,
    UnsubscribeView,
)

urlpatterns = [
    path("webhook/", ResendWebhookView.as_view(), name="emails-webhook"),
    path(
        "unsubscribe/<str:token>/",
        UnsubscribeView.as_view(),
        name="emails-unsubscribe",
    ),
    path(
        "me/preferences/",
        MyEmailPreferencesView.as_view(),
        name="emails-my-preferences",
    ),
    path(
        "preferences/<str:token>/",
        EmailPreferencesView.as_view(),
        name="emails-preferences",
    ),
]
