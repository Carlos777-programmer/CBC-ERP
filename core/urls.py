from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView

from . import views

urlpatterns = [
    # Auth e PWA
    path("", views.CustomLoginView.as_view(), name="login"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path(
        "sw.js",
        TemplateView.as_view(
            template_name="core/sw.js", content_type="application/javascript"
        ),
        name="service_worker",
    ),

    # Fechamento diário de caixa (substitui OS/agendamento no balcão)
    path("caixa/", views.fechamentos_list, name="fechamentos_list"),
    path("caixa/novo/", views.fechamento_create, name="fechamento_create"),
    path("caixa/<int:pk>/editar/", views.fechamento_update, name="fechamento_update"),
    path("caixa/<int:pk>/excluir/", views.fechamento_delete, name="fechamento_delete"),

    # Gastos e sangrias (mantém a base do módulo antigo)
    path("gastos/", views.gastos_list, name="gastos_list"),
    path("gastos/novo/", views.gasto_create, name="gasto_create"),
    path("gastos/<int:pk>/editar/", views.gasto_update, name="gasto_update"),
    path("gastos/deletar/<int:pk>/", views.gasto_delete, name="gasto_delete"),

    # Bebidas e contagem periódica de estoque
    path("bebidas/", views.bebidas_list, name="bebidas_list"),
    path("bebidas/nova/", views.bebida_create, name="bebida_create"),
    path("bebidas/<int:pk>/editar/", views.bebida_update, name="bebida_update"),
    path("bebidas/<int:pk>/excluir/", views.bebida_delete, name="bebida_delete"),
    path("estoque/contagens/", views.contagens_list, name="contagens_list"),
    path("estoque/contagens/nova/", views.contagem_create, name="contagem_create"),
]
