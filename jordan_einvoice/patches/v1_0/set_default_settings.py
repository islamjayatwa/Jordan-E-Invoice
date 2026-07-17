"""Patch: insert default Jordan eInvoice Settings document."""


def execute():
    from jordan_einvoice.install import create_default_settings

    create_default_settings()
