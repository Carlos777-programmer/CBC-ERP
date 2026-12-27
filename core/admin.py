from django.contrib import admin

from .models import Bebida, ContagemEstoque, FechamentoDiario, Gasto


@admin.register(FechamentoDiario)
class FechamentoDiarioAdmin(admin.ModelAdmin):
    list_display = (
        "data_referencia",
        "valor_pix",
        "valor_dinheiro",
        "valor_cartao",
        "valor_fiado",
        "total_faturado",
        "diferenca_caixa",
        "criado_por",
    )
    list_filter = ("data_referencia",)
    date_hierarchy = "data_referencia"
    search_fields = ("observacoes",)


@admin.register(Gasto)
class GastoAdmin(admin.ModelAdmin):
    list_display = ("data", "tipo", "descricao", "categoria", "valor", "fechamento")
    list_filter = ("tipo", "categoria", "data")
    search_fields = ("descricao", "observacoes")


@admin.register(Bebida)
class BebidaAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "categoria",
        "unidades_por_fardo",
        "custo_unitario",
        "preco_venda",
        "estoque_unidades",
        "estoque_minimo",
        "ativo",
    )
    list_filter = ("ativo", "categoria")
    search_fields = ("nome",)


@admin.register(ContagemEstoque)
class ContagemEstoqueAdmin(admin.ModelAdmin):
    list_display = ("data_contagem", "bebida", "quantidade_contada", "consumo_estimado")
    list_filter = ("data_contagem", "bebida")
