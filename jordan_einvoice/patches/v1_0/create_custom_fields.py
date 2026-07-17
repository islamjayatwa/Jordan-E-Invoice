"""Patch: create all custom fields for Jordan eFatoora."""


def execute():
    from jordan_einvoice.install import create_custom_fields

    create_custom_fields()
