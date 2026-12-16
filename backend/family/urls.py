
from django.urls import path
from .views import( 
  FamilyListCreateView, 
  FamilyMembersView,
  AssetListCreateView,
  AssetDetailView ,
  MaintenanceListCreateView,
  MaintenanceDetailView,
  ExpenseListCreateView,
  ExpenseDetailView,
  WarrantyListView,
  FamilyDashboardView,
  NotificationListCreateView,
  NotificationDetailView,
  WarrantyAlertView,
  WarrantyNotificationGenerateView,
  MaintenanceNotificationGenerateView,
  FamilyInvitationCreateView,
  FamilyJoinRequestCreateView,
  FamilyJoinRequestListView,
  FamilyJoinRequestApproveView,
  FamilyJoinRequestRejectView,
  FamilyInvitationDeactivateView,
  )


urlpatterns = [
    path('', FamilyListCreateView.as_view(), name='family-list-create'),
    path('members/',FamilyMembersView.as_view(),name='family-members'),
    path('assets/',AssetListCreateView.as_view(),name='asset-list-create'),
    path('assets/<int:pk>/',AssetDetailView.as_view(), name='asset-detail'),
    path('maintenance/', MaintenanceListCreateView.as_view(), name='maintenance-list-create'),
    path('maintenance/<int:pk>/', MaintenanceDetailView.as_view(), name='maintenance-detail'),
    path('expenses/', ExpenseListCreateView.as_view(), name='expense-list-create'),
    path('expenses/<int:pk>/', ExpenseDetailView.as_view(), name='expense-detail'),
    path('warranties/', WarrantyListView.as_view(), name='warranty-list'),
    path('dashboard/', FamilyDashboardView.as_view(), name='family-dashboard'),
    path('notifications/', NotificationListCreateView.as_view(), name='notifications'),
    path('notifications/<int:pk>/', NotificationDetailView.as_view(), name='notification-detail'),
    path('warranty-alerts/', WarrantyAlertView.as_view(), name='warranty-alerts'),
    path('warranty-alerts/generate/', WarrantyNotificationGenerateView.as_view(), name='generate-warranty-notifications'),
    path('maintenance-alerts/generate/',MaintenanceNotificationGenerateView.as_view(),name='generate-maintenance-notifications'),
    path('invitations/', FamilyInvitationCreateView.as_view(), name='family-invitation-create'),

    path('join-requests/', FamilyJoinRequestCreateView.as_view(), name='family-join-request-create'),

    path('join-requests/pending/', FamilyJoinRequestListView.as_view(), name='family-join-request-list'),

    path('join-requests/<int:pk>/approve/', FamilyJoinRequestApproveView.as_view(), name='family-join-request-approve'),

    path('join-requests/<int:pk>/reject/', FamilyJoinRequestRejectView.as_view(), name='family-join-request-reject'),
    
    path('invitations/<int:pk>/deactivate/',FamilyInvitationDeactivateView.as_view(),name='family-invitation-deactivate' ),
]