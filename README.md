# yaml2flow

<p align="center"><img width="310" src="https://raw.githubusercontent.com/Kings-Products/yaml2flow/main/docs/logo.svg" alt="yaml2flow"/></p>

[![Version](https://img.shields.io/pypi/v/yaml2flow?label=version&color=orange)](https://pypi.org/project/yaml2flow/)
[![CI](https://img.shields.io/github/actions/workflow/status/Kings-Products/yaml2flow/main.yml?branch=main&event=push&label=CI)](https://github.com/Kings-Products/yaml2flow/actions/workflows/main.yml?query=branch%3Amain)
![Python](https://img.shields.io/badge/python-3.11+-blue?logo=python)
[![Documentation](https://img.shields.io/badge/GitHub_Pages-documentation-8250df?logo=githubpages&logoColor=white)](https://kings-products.github.io/yaml2flow/)
[![License](https://img.shields.io/badge/license-Apache--2.0-brightgreen)](https://github.com/Kings-Products/yaml2flow/blob/main/LICENSE)

Write your flow in a YAML file and yaml2flow draws it as an HTML page.

A Python command line tool and library. Any process made of steps can be drawn: an order, a routine, an approval, a
release. You describe the cards, the steps of each one and what it passes on, and it places the cards and draws the
lines. It also draws maps of who relates to whom, such as the services of a system. The page is a single file that opens
from disk and loads nothing from the network.

<p align="center"><img width="97%" src="https://raw.githubusercontent.com/Kings-Products/yaml2flow/main/docs/assets/demo.png" alt="Drawing of an online order: Payment leads to Packing and Invoice, and both lead to Delivery"/></p>

> [!NOTE]
> The file follows yaml2flow's own format. It does not read the YAML of other tools, such as a GitHub Actions
> workflow. This is an early version: the format may still change.

<details>
<summary>Index</summary>

- [Requirements](#requirements)
- [Install](#install)
- [Quick start](#quick-start)
- [Documentation](#documentation)
- [Third-party software](#third-party-software)
- [Author](#author)

</details>

## Requirements

| Tool | Version |
|---|---|
| Python | 3.11 or newer |

## Install

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install yaml2flow
```

## Quick start

Save this as `order.yml`. It is a shorter version of the flow in the image, which is
[online-order.yml](https://github.com/Kings-Products/yaml2flow/blob/main/examples/online-order.yml).

```yaml
name: Online order
cards:
  payment:
    name: Payment
    passes:
      packing: items to pack
      invoice: amount paid
    steps:
      - Check the card
      - Hold the items
  packing:
    name: Packing
    needs: [payment]
    passes: [packed box]
    steps:
      - Pick the items
      - name: Close the box
        waits: someone checks it
  invoice:
    name: Invoice
    needs: [payment]
    passes: [invoice number]
    steps:
      - Write the invoice
  delivery:
    name: Delivery
    needs: [packing, invoice]
    steps:
      - Print the label
```

`needs` says which cards come before, and `passes` what a card hands to the next ones.

```bash
# Draw the flow, then open order.html
yaml2flow build order.yml -o order.html
```

The same from Python:

```python
from pathlib import Path

from yaml2flow import page, read_flow

Path("order.html").write_text(page(read_flow("order.yml")), encoding="utf-8")
```

For who relates to whom, with no order of steps, write [a map](https://kings-products.github.io/yaml2flow/reference/flow-file/#maps)
instead of cards.

## Documentation

> [!IMPORTANT]
> The [site](https://kings-products.github.io/yaml2flow/) has the complete documentation.

## Third-party software

| Name | What for | Licence |
|---|---|---|
| [Jinja](https://github.com/pallets/jinja) | Python dependency: page templates | BSD-3-Clause |
| [PyYAML](https://github.com/yaml/pyyaml) | Python dependency: YAML | MIT |

## Author

<table>
    <tr>
        <td align="center">
            <a href="https://github.com/Gui25Reis">
                <img src="https://avatars1.githubusercontent.com/u/48360732" width="100px;" alt="Gui Reis's profile picture at GitHub"/><br>
                <sub>
                    <b>Gui Reis</b>
                </sub>
            </a>
        </td>
    </tr>
</table>
