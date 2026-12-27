from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Bebida, ContagemEstoque, FechamentoDiario, Gasto


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({
            "placeholder": "Digite seu usuário",
            "class": "input-custom",
        })
        self.fields["password"].widget.attrs.update({
            "placeholder": "Digite sua senha",
        })


class GastoForm(forms.ModelForm):
    class Meta:
        model = Gasto
        fields = ["tipo", "descricao", "valor", "data", "categoria", "fechamento", "observacoes"]
        widgets = {
            "tipo": forms.Select(attrs={"class": "form-control"}),
            "descricao": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ex: Gelo, fornecedor, luz..."}
            ),
            "valor": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "placeholder": "0.00"}
            ),
            "data": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "categoria": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ex: Operacional, Fixos, Sangria..."}
            ),
            "fechamento": forms.Select(attrs={"class": "form-control"}),
            "observacoes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class FechamentoDiarioForm(forms.ModelForm):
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
            "observacoes": forms.Textarea(
                attrs={"class": "form-control", "rows": 2, "placeholder": "Ex: movimento de sábado, jogo..."}
            ),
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
