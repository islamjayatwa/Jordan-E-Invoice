from setuptools import setup, find_packages

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

# Read version directly from __init__.py — no frappe import needed at build time
version = "1.0.0"
with open("jordan_einvoice/__init__.py") as f:
    for line in f:
        if line.startswith("__version__"):
            version = line.split("=")[1].strip().strip('"').strip("'")
            break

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
