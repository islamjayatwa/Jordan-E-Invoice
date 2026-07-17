from setuptools import setup, find_packages

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

# get version from __version__ variable in jordan_einvoice/__init__.py
from frappe.utils.install import get_attr_from_module

version = get_attr_from_module("jordan_einvoice", "__version__")

setup(
    name="jordan_einvoice",
    version=version,
    description="Jordan eFatoora — ERPNext integration with Jordan's ISTD e-invoicing system",
    author="Your Company",
    author_email="support@yourcompany.com",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=install_requires,
)
