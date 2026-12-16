"""

URL configuration for my_project project.



The `urlpatterns` list routes URLs to views. For more information please see:

    https://docs.djangoproject.com/en/6.1/topics/http/urls/

Examples:

Function views

    1. Add an import:  from my_app import views

    2. Add a URL to urlpatterns:  path('', views.home, name='home')

Class-based views

    1. Add an import:  from other_app.views import Home

    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')

Including another URLconf

    1. Import the include() function: from django.urls import include, path

    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))

"""

from django.contrib import admin

from django.contrib.auth import views as auth_views

from django.urls import path

from django.views.generic import RedirectView



from my_app import views



urlpatterns = [

    path('', views.startup, name='startup'),

    path('learn-more/', views.learn_more, name='learn_more'),

    path('dashboard/', views.home, name='home'),

    path('workspace/sheet-status/', views.sheet_status, name='sheet_status'),

    path('registrar/', views.registrar, name='registrar'),
    path('registrar/edit/', views.registrar_edit, name='registrar_edit'),

    path(

        'registrar/special-clients/',

        views.special_clients,

        name='special_clients',

    ),

    path(

        'registrar/special-clients/edit/',

        views.special_clients_edit,

        name='special_clients_edit',

    ),

    path('utpras/', views.utpras, name='utpras'),

    path('utpras/edit/', views.utpras_edit, name='utpras_edit'),

    path('utpras/mcc-rpl/', views.utpras, {'tab': 'mcc-rpl'}, name='utpras_mcc_rpl'),

    path('utpras/registered-diploma/', views.utpras, {'tab': 'registered-diploma'}, name='utpras_registered_diploma'),

    path('compliance-audit/', views.compliance_audit, name='compliance_audit'),

    path(

        'compliance-audit/edit/',

        views.compliance_audit_edit,

        name='compliance_audit_edit',

    ),

    path('rtc-meet/', views.rtc_meet, name='rtc_meet'),

    path('rtc-meet/api/', views.rtc_meet_api, name='rtc_meet_api'),

    path(

        'compliance-audit/assessment/',

        views.compliance_audit,

        {'tab': 'assessment'},

        name='compliance_audit_assessment',

    ),

    path(

        'accounts/login/',

        auth_views.LoginView.as_view(

            template_name='pages/login.html',

            redirect_authenticated_user=True,

        ),

        name='login',

    ),

    path(

        'accounts/logout/',

        auth_views.LogoutView.as_view(),

        name='logout',

    ),

    path('accounts/staff/', views.staff_list, name='staff_list'),

    path('accounts/staff/new/', views.staff_create, name='staff_create'),
    path('accounts/staff/<int:user_id>/password/', views.staff_password_reset, name='staff_password_reset'),

    path(

        'workspace/<slug:office_key>/<slug:dataset_key>/edit/',

        views.dataset_edit,

        name='dataset_edit',

    ),

    path(

        'workspace/<slug:office_key>/<slug:dataset_key>/workbook/',

        views.dataset_workbook,

        name='dataset_workbook',

    ),

    path('startup/', RedirectView.as_view(pattern_name='startup', permanent=False)),

    path('admin/', admin.site.urls),

]

