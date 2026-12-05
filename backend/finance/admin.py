from django.contrib import admin

from . import models

for model in [models.InvestmentCredit, models.CooperativeCultivationCredit, models.ProductCredit,
              models.BankRankCredit, models.Document, models.Payment, models.Installment]:
    admin.site.register(model)
