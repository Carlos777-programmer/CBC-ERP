from datetime import date, datetime, timedelta
from decimal import Decimal
import json

from django import forms
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import GastoForm, LoginForm
from .models import Bebida, ContagemEstoque, FechamentoDiario, Gasto

TIPOS_FILTRO_VALIDOS = ("dia", "mes", "trimestre", "semanal", "ano", "tudo")


class FechamentoDiarioModelForm(forms.ModelForm):
    class Meta:
        model = FechamentoDiario
        fields = [
            "data_referencia",
            "troco_inicial",
            "valor_pix",
            "valor_dinheiro",
            "valor_cartao",
            "valor_fiado",
            "dinheiro_contado",
            "observacoes",
        ]
        widgets = {
            "data_referencia": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "troco_inicial": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "valor_pix": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "valor_dinheiro": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "valor_cartao": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "valor_fiado": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "dinheiro_contado": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "observacoes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class BebidaForm(forms.ModelForm):
    class Meta:
        model = Bebida
        fields = [
            "nome",
            "categoria",
            "unidades_por_fardo",
            "custo_unitario",
            "preco_venda",
            "estoque_unidades",
            "estoque_minimo",
            "ativo",
        ]
        widgets = {
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "categoria": forms.TextInput(attrs={"class": "form-control"}),
            "unidades_por_fardo": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "custo_unitario": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "preco_venda": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "estoque_unidades": forms.NumberInput(attrs={"class": "form-control"}),
            "estoque_minimo": forms.NumberInput(attrs={"class": "form-control"}),
            "ativo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ContagemEstoqueForm(forms.ModelForm):
    class Meta:
        model = ContagemEstoque
        fields = ["bebida", "data_contagem", "quantidade_contada", "observacoes"]
        widgets = {
            "bebida": forms.Select(attrs={"class": "form-control"}),
            "data_contagem": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "quantidade_contada": forms.NumberInput(attrs={"class": "form-control"}),
            "observacoes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


def _resolver_parametros_filtro(request):
    hoje_local = timezone.localdate()
    hoje_iso = timezone.localtime(timezone.now())

    tipo_filtro = request.GET.get("tipo", "mes").strip()
    if tipo_filtro not in TIPOS_FILTRO_VALIDOS:
        tipo_filtro = "tudo"

    dia_param = request.GET.get("dia", hoje_local.strftime("%Y-%m-%d")).strip()
    mes_param = request.GET.get("mes", str(hoje_local.month).zfill(2)).strip()
    trimestre_param = request.GET.get("trimestre", "1").strip()
    semana_param = request.GET.get("semana", str(hoje_iso.isocalendar()[1])).strip()
    ano_param = request.GET.get("ano", str(hoje_local.year)).strip()

    try:
        ano = int(ano_param)
    except ValueError:
        ano = hoje_local.year

    try:
        data_dia = date.fromisoformat(dia_param)
    except ValueError:
        data_dia = hoje_local
        dia_param = data_dia.strftime("%Y-%m-%d")

    try:
        mes = int(mes_param)
        if not 1 <= mes <= 12:
            mes = hoje_local.month
    except ValueError:
        mes = hoje_local.month

    try:
        trimestre = int(trimestre_param)
        if trimestre not in (1, 2, 3, 4):
            trimestre = 1
    except ValueError:
        trimestre = 1

    try:
        semana = int(semana_param)
        if not 1 <= semana <= 53:
            semana = hoje_iso.isocalendar()[1]
    except ValueError:
        semana = hoje_iso.isocalendar()[1]

    return {
        "tipo_filtro": tipo_filtro,
        "dia_param": dia_param,
        "data_dia": data_dia,
        "mes_param": str(mes).zfill(2),
        "mes": mes,
        "trimestre_param": str(trimestre),
        "trimestre": trimestre,
        "semana_param": str(semana),
        "semana": semana,
        "ano": ano,
        "ano_param": str(ano),
        "hoje_local": hoje_local,
        "hoje_iso": hoje_iso,
    }


def _filtrar_por_periodo(qs, campo_data, params, is_datetime=False):
    tipo = params["tipo_filtro"]
    ano = params["ano"]

    if tipo == "dia":
        dia = params["data_dia"]
        if is_datetime:
            tz = timezone.get_current_timezone()
            inicio = timezone.make_aware(datetime.combine(dia, datetime.min.time()), tz)
            fim = inicio + timedelta(days=1)
            return qs.filter(**{f"{campo_data}__gte": inicio, f"{campo_data}__lt": fim})
        return qs.filter(**{campo_data: dia})

    if tipo == "mes":
        return qs.filter(**{f"{campo_data}__year": ano, f"{campo_data}__month": params["mes"]})

    if tipo == "trimestre":
        meses_map = {1: [1, 2, 3], 2: [4, 5, 6], 3: [7, 8, 9], 4: [10, 11, 12]}
        meses = meses_map.get(params["trimestre"], [1, 2, 3])
        return qs.filter(**{f"{campo_data}__year": ano, f"{campo_data}__month__in": meses})

    if tipo == "semanal":
        return qs.filter(**{f"{campo_data}__year": ano, f"{campo_data}__week": params["semana"]})

    if tipo == "ano":
        return qs.filter(**{f"{campo_data}__year": ano})

    return qs


class CustomLoginView(LoginView):
    template_name = "core/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


def _soma_faturamento_qs(qs) -> Decimal:
    agg = qs.aggregate(
        pix=Sum("valor_pix"),
        din=Sum("valor_dinheiro"),
        car=Sum("valor_cartao"),
        fia=Sum("valor_fiado"),
    )
    return (
        (agg["pix"] or Decimal("0.00"))
        + (agg["din"] or Decimal("0.00"))
        + (agg["car"] or Decimal("0.00"))
        + (agg["fia"] or Decimal("0.00"))
    )


@login_required
def dashboard(request):
    params = _resolver_parametros_filtro(request)
    tipo_filtro = params["tipo_filtro"]
    ano = params["ano"]

    fechamentos_query = _filtrar_por_periodo(
        FechamentoDiario.objects.all(), "data_referencia", params, is_datetime=False
    )
    gastos_query = _filtrar_por_periodo(Gasto.objects.all(), "data", params, is_datetime=False)

    faturamento_periodo = _soma_faturamento_qs(fechamentos_query)
    sangrias_periodo = gastos_query.filter(tipo="SANGRIA").aggregate(total=Sum("valor"))["total"] or Decimal("0.00")
    despesas_periodo = gastos_query.filter(tipo="DESPESA").aggregate(total=Sum("valor"))["total"] or Decimal("0.00")
    gastos_periodo = sangrias_periodo + despesas_periodo
    lucro_periodo = faturamento_periodo - gastos_periodo

    meses_labels = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
    serie_faturamento = []
    serie_gastos = []
    serie_lucro = []

    if tipo_filtro in ("dia", "mes", "trimestre", "ano", "tudo"):
        grafico_labels = meses_labels
        for m in range(1, 13):
            base_fech = FechamentoDiario.objects.filter(data_referencia__month=m)
            base_gasto = Gasto.objects.filter(data__month=m)
            if tipo_filtro != "tudo":
                base_fech = base_fech.filter(data_referencia__year=ano)
                base_gasto = base_gasto.filter(data__year=ano)

            fat_m = float(_soma_faturamento_qs(base_fech))
            gas_m = float(base_gasto.aggregate(total=Sum("valor"))["total"] or 0)
            serie_faturamento.append(fat_m)
            serie_gastos.append(gas_m)
            serie_lucro.append(fat_m - gas_m)
    else:
        grafico_labels = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
        for dia_iso in range(1, 8):
            fech_d = [f for f in fechamentos_query if f.data_referencia.isoweekday() == dia_iso]
            gas_d = sum(float(g.valor or 0) for g in gastos_query if g.data.isoweekday() == dia_iso)
            fat_d = sum(float(f.total_faturado) for f in fech_d)
            serie_faturamento.append(fat_d)
            serie_gastos.append(gas_d)
            serie_lucro.append(fat_d - gas_d)

    gastos_por_cat = (
        gastos_query.values("categoria").annotate(total=Sum("valor")).order_by("-total")
    )
    pizza_labels = [item["categoria"] or "Sem categoria" for item in gastos_por_cat if item["total"]]
    pizza_valores = [float(item["total"]) for item in gastos_por_cat if item["total"]]

    bebidas_alerta = Bebida.objects.filter(
        ativo=True, estoque_unidades__lte=F("estoque_minimo")
    ).order_by("estoque_unidades")

    context = {
        "faturamento_periodo": faturamento_periodo,
        "gastos_periodo": gastos_periodo,
        "sangrias_periodo": sangrias_periodo,
        "despesas_periodo": despesas_periodo,
        "lucro_periodo": lucro_periodo,
        "recentes_fechamentos": fechamentos_query[:10],
        "bebidas_alerta": bebidas_alerta,
        "tipo_filtro": tipo_filtro,
        "dia_atual": params["dia_param"],
        "mes_atual": params["mes_param"],
        "trimestre_atual": params["trimestre_param"],
        "semana_atual": params["semana_param"],
        "ano_atual": params["ano_param"],
        "grafico_labels_json": json.dumps(grafico_labels, cls=DjangoJSONEncoder),
        "serie_faturamento_json": json.dumps(serie_faturamento, cls=DjangoJSONEncoder),
        "serie_gastos_json": json.dumps(serie_gastos, cls=DjangoJSONEncoder),
        "serie_lucro_json": json.dumps(serie_lucro, cls=DjangoJSONEncoder),
        "pizza_labels_json": json.dumps(pizza_labels, cls=DjangoJSONEncoder),
        "pizza_valores_json": json.dumps(pizza_valores, cls=DjangoJSONEncoder),
    }
    return render(request, "core/dashboard.html", context)


# --- Fechamento diário de caixa ---


@login_required
def fechamentos_list(request):
    params = _resolver_parametros_filtro(request)
    fechamentos = _filtrar_por_periodo(
        FechamentoDiario.objects.all(), "data_referencia", params, is_datetime=False
    )
    total_periodo = _soma_faturamento_qs(fechamentos)
    context = {
        "fechamentos": fechamentos,
        "total_periodo": total_periodo,
        "tipo_filtro": params["tipo_filtro"],
        "dia_atual": params["dia_param"],
        "mes_atual": params["mes_param"],
        "trimestre_atual": params["trimestre_param"],
        "semana_atual": params["semana_param"],
        "ano_atual": params["ano_param"],
    }
    return render(request, "core/fechamentos_list.html", context)


@login_required
def fechamento_create(request):
    if request.method == "POST":
        form = FechamentoDiarioModelForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.criado_por = request.user
            obj.save()
            return redirect("fechamentos_list")
    else:
        form = FechamentoDiarioModelForm(initial={"data_referencia": timezone.localdate()})
    return render(request, "core/fechamento_form.html", {"form": form})


@login_required
def fechamento_update(request, pk):
    fechamento = get_object_or_404(FechamentoDiario, pk=pk)
    if request.method == "POST":
        form = FechamentoDiarioModelForm(request.POST, instance=fechamento)
        if form.is_valid():
            form.save()
            return redirect("fechamentos_list")
    else:
        form = FechamentoDiarioModelForm(instance=fechamento)
    return render(request, "core/fechamento_form.html", {"form": form, "editando": True})


class FechamentoDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = FechamentoDiario
    template_name = "core/fechamento_confirm_delete.html"
    success_url = reverse_lazy("fechamentos_list")

    def test_func(self):
        return self.request.user.is_staff


fechamento_delete = FechamentoDeleteView.as_view()


# --- Gastos e sangrias ---


@login_required
def gastos_list(request):
    params = _resolver_parametros_filtro(request)
    ano = params["ano"]
    gastos = _filtrar_por_periodo(Gasto.objects.all(), "data", params, is_datetime=False)
    total_filtrado = gastos.aggregate(total=Sum("valor"))["total"] or Decimal("0.00")
    total_ano = Gasto.objects.filter(data__year=ano).aggregate(total=Sum("valor"))["total"] or Decimal("0.00")
    context = {
        "gastos": gastos,
        "total_filtrado": total_filtrado,
        "total_ano": total_ano,
        "tipo_filtro": params["tipo_filtro"],
        "dia_atual": params["dia_param"],
        "mes_atual": params["mes_param"],
        "trimestre_atual": params["trimestre_param"],
        "semana_atual": params["semana_param"],
        "ano_atual": params["ano_param"],
    }
    return render(request, "core/gastos_list.html", context)


@login_required
def gasto_create(request):
    if request.method == "POST":
        form = GastoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("gastos_list")
    else:
        form = GastoForm()
    return render(request, "core/gasto_form.html", {"form": form})


@login_required
def gasto_update(request, pk):
    gasto = get_object_or_404(Gasto, pk=pk)
    if request.method == "POST":
        form = GastoForm(request.POST, instance=gasto)
        if form.is_valid():
            form.save()
            return redirect("gastos_list")
    else:
        form = GastoForm(instance=gasto)
    return render(request, "core/gasto_form.html", {"form": form, "editando": True})


@login_required
def gasto_delete(request, pk):
    gasto = get_object_or_404(Gasto, pk=pk)
    if request.method == "POST":
        gasto.delete()
        return redirect("gastos_list")
    return render(request, "core/gasto_confirm_delete.html", {"gasto": gasto})


# --- Bebidas e contagem periódica ---


@login_required
def bebidas_list(request):
    query = request.GET.get("q", "").strip()
    bebidas = Bebida.objects.all()
    if query:
        bebidas = bebidas.filter(Q(nome__icontains=query) | Q(categoria__icontains=query))
    return render(request, "core/bebidas_list.html", {"bebidas": bebidas, "query": query})


class BebidaCreateView(LoginRequiredMixin, CreateView):
    model = Bebida
    form_class = BebidaForm
    template_name = "core/bebida_form.html"
    success_url = reverse_lazy("bebidas_list")


class BebidaUpdateView(LoginRequiredMixin, UpdateView):
    model = Bebida
    form_class = BebidaForm
    template_name = "core/bebida_form.html"
    success_url = reverse_lazy("bebidas_list")


class BebidaDeleteView(LoginRequiredMixin, DeleteView):
    model = Bebida
    template_name = "core/bebida_confirm_delete.html"
    success_url = reverse_lazy("bebidas_list")


bebida_create = BebidaCreateView.as_view()
bebida_update = BebidaUpdateView.as_view()
bebida_delete = BebidaDeleteView.as_view()


@login_required
def contagens_list(request):
    contagens = ContagemEstoque.objects.select_related("bebida")[:100]
    return render(request, "core/contagens_list.html", {"contagens": contagens})


@login_required
def contagem_create(request):
    if request.method == "POST":
        form = ContagemEstoqueForm(request.POST)
        if form.is_valid():
            contagem = form.save(commit=False)
            bebida = contagem.bebida
            consumo = max(bebida.estoque_unidades - contagem.quantidade_contada, 0)
            contagem.consumo_estimado = consumo
            contagem.save()
            bebida.estoque_unidades = contagem.quantidade_contada
            bebida.save(update_fields=["estoque_unidades"])
            return redirect("contagens_list")
    else:
        form = ContagemEstoqueForm(initial={"data_contagem": timezone.localdate()})
    return render(request, "core/contagem_form.html", {"form": form})
