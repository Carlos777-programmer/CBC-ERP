from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class FechamentoDiario(models.Model):
    data_referencia = models.DateField(unique=True, verbose_name="Data de Referência")
    troco_inicial = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Troco Inicial (R$)"
    )
    valor_pix = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Pix (R$)"
    )
    valor_dinheiro = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Dinheiro (R$)"
    )
    valor_cartao = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Cartão (R$)"
    )
    valor_fiado = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Fiado / Prazo (R$)"
    )
    dinheiro_contado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Dinheiro Contado no Fechamento (R$)",
    )
    observacoes = models.TextField(blank=True, null=True, verbose_name="Observações")
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Responsável",
    )
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Registado em")

    class Meta:
        ordering = ["-data_referencia"]
        verbose_name = "Fechamento Diário"
        verbose_name_plural = "Fechamentos Diários"

    @property
    def total_faturado(self) -> Decimal:
        return self.valor_pix + self.valor_dinheiro + self.valor_cartao + self.valor_fiado

    @property
    def diferenca_caixa(self) -> Decimal | None:
        if self.dinheiro_contado is None:
            return None
        return self.dinheiro_contado - (self.troco_inicial + self.valor_dinheiro)

    def __str__(self):
        return f"Caixa {self.data_referencia.strftime('%d/%m/%Y')} — R$ {self.total_faturado}"


class Gasto(models.Model):
    TIPO_CHOICES = [
        ("DESPESA", "Despesa / Fornecedor"),
        ("SANGRIA", "Sangria de Caixa"),
    ]

    descricao = models.CharField(max_length=200, verbose_name="Descrição")
    valor = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Valor (R$)")
    data = models.DateField(default=timezone.now, verbose_name="Data")
    tipo = models.CharField(
        max_length=15, choices=TIPO_CHOICES, default="DESPESA", verbose_name="Tipo"
    )
    categoria = models.CharField(
        max_length=100, blank=True, null=True, verbose_name="Categoria"
    )
    fechamento = models.ForeignKey(
        FechamentoDiario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="gastos",
        verbose_name="Fechamento Associado",
    )
    observacoes = models.TextField(blank=True, null=True, verbose_name="Observações")

    class Meta:
        ordering = ["-data", "-id"]

    def __str__(self):
        return f"{self.descricao} - R$ {self.valor} ({self.data.strftime('%d/%m/%Y')})"


class Bebida(models.Model):
    nome = models.CharField(max_length=120, verbose_name="Nome")
    categoria = models.CharField(max_length=60, blank=True, null=True, verbose_name="Categoria")
    unidades_por_fardo = models.PositiveIntegerField(
        default=1, verbose_name="Unidades por Fardo/Caixa"
    )
    custo_unitario = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Custo Unitário (R$)"
    )
    preco_venda = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"), verbose_name="Preço de Venda (R$)"
    )
    estoque_unidades = models.IntegerField(default=0, verbose_name="Estoque Atual (un)")
    estoque_minimo = models.IntegerField(default=0, verbose_name="Estoque Mínimo (un)")
    ativo = models.BooleanField(default=True, verbose_name="Ativo")

    class Meta:
        ordering = ["nome"]

    @property
    def abaixo_do_minimo(self) -> bool:
        return self.estoque_unidades <= self.estoque_minimo

    def __str__(self):
        return f"{self.nome} ({self.estoque_unidades} un)"


class ContagemEstoque(models.Model):
    bebida = models.ForeignKey(
        Bebida, on_delete=models.CASCADE, related_name="contagens", verbose_name="Bebida"
    )
    data_contagem = models.DateField(default=timezone.now, verbose_name="Data da Contagem")
    quantidade_contada = models.IntegerField(verbose_name="Quantidade Contada (un)")
    consumo_estimado = models.IntegerField(
        default=0, verbose_name="Consumo Estimado desde Última Contagem (un)"
    )
    observacoes = models.TextField(blank=True, null=True, verbose_name="Observações")

    class Meta:
        ordering = ["-data_contagem", "-id"]

    def __str__(self):
        return f"{self.bebida.nome} — {self.quantidade_contada} un ({self.data_contagem})"
