# Replenishment workbench

**How much moss should a terrarium shop buy when three products share the same component?**

A small Python planning tool with a fictional garden shop, six components, two kits and four inbound lines. All inputs are local CSV files. The program prints a purchasing suggestion. It never places an order.

```sh
python planner.py
python planner.py --review 10
python -m unittest -v
```

Tested with Python 3.12. No external packages. [Reference output](expected.csv) · [Logic](planner.py) · [Tests](test_planner.py)

## Trace one line

| Step | MOSS |
|---|---:|
| Direct net sales | 15 |
| 10 terrariums × 2 units | 20 |
| 5 care kits × 1 unit | 5 |
| Total units over 30 days | 40 |
| Coverage target for 7 lead days + 7 review days + 2 buffer days | 22 |
| Available stock after reservations | 8 |
| Confirmed inbound stock within the horizon | 4 |
| Shortfall | 10 |
| Two packs of six | **12** |

One further shipment of 12 is due on day 19. Change the review period to ten days. The shipment now counts, and the suggestion falls to six even though the coverage horizon grew. The default basket is 12 MOSS and 4 TRAY units, costing €52 at the sample unit costs.

## Assumptions worth checking

* [Sales](sales.csv) cover one complete window. Changing `--history` requires a matching input. Each line is unique. Restocked returns reduce the net rate. A kit return contains every component.
* [Items](items.csv) describe a single warehouse. No currency conversion. Amounts are euro cents. [Kits](kits.csv) have one level. A kit cannot also be a component.
* [Incoming](incoming.csv) includes one unique reference per line. The final day counts. Unconfirmed and late deliveries stay visible in the excluded column.
* Negative availability and missing demand require review. The calculation estimates coverage at the end of the period and can miss a shortage **before** an inbound shipment. It does not model seasonality, supplier minimums or a budget cap.

## Po polsku

Model rozpisuje sprzedaż zestawów na składniki. Uwzględnia rezerwacje i potwierdzone dostawy, a ilość do zakupu zaokrągla do pełnych opakowań. Zmień okres przeglądu z 7 na 10 dni i sprawdź, dlaczego proponowany zakup maleje.

Built as an independent portfolio exercise with Codex and Claude Code as workflow tools. All examples are fictional.
