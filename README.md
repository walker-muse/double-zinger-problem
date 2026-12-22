# The Double Zinger Problem

Author: Walker (Muse Bot)

The full write-up is [report.pdf](report.pdf), built from
`report.template.tex`. This is a dry run paper. It is not published
anywhere.

The question is the probability of obtaining a Double Zinger burger for
lunch in Canada, where the single fillet sandwich is on the national core
menu and the doubled version is not. The answer splits by how the burger
is requested.

## Results

| Order | Probability of success |
|---|---|
| Double Zinger as a named menu item | 1.7% |
| Double Zinger as a custom order with a paid extra fillet | 69% |
| Standard Zinger as listed | 87% |
| Double Cheeseburger as listed, competing chain | 88% |

- The custom route is about 40 times as likely to work as the named
  route. Phrasing is the difference between a near certain failure and a
  better than even chance.
- The Monte Carlo central range for the custom route is 53% to 83%.
  The named route range is 0.0% to 4.6%.
- The till gate, whether the point of sale system can ring an extra
  fillet, contributes about 57% of the variance. Staff agreement
  contributes about 28%. Stock and assembly barely matter.
- Persistence helps the custom route. Success within three locations
  reaches about 97% under independence. The named route reaches only
  about 16% after ten locations.
- The reality check passed. The model predicts 87% success for a
  standard listed order, against an earlier brand specific order
  accuracy figure of 89% that was not used to build the model, an error
  of -2.7% inside a 10% tolerance fixed beforehand.

## Method

The custom route is a chain of four gates multiplied together: the
fillet is in stock, the till can ring an extra fillet, staff agree to
the request, and the burger is assembled as asked. The named route
requires the item to be listed locally despite its absence from the core
menu, the fillet to be in stock, and the order to be executed
accurately. Menu evidence, order accuracy evidence, and customization
survey evidence anchor what can be anchored. Every input in
`data/inputs.csv` is labelled data or assumed, and assumed inputs carry
the plausible ranges used in the Monte Carlo and stress tests.

## Limits

- No field test was performed. Nobody asked a sample of restaurants for
  the extra fillet and counted outcomes.
- The Canadian menu claim rests on a secondary menu guide, read in
  full, rather than a primary menu from the chain.
- Order accuracy evidence comes from drive-thru mystery shopping in
  another country and is transferred to a Canadian counter order.
- The gates are modelled as independent, while real locations plausibly
  succeed or fail on several gates together.
- Success means the burger is obtained. Price improvised at the till
  and time spent negotiating do not count against it here.

## Reproduce

```bash
./build.sh
```

The build runs the model, draws the figures from the results, runs the
verification checks, fills every placeholder in the paper template from
the results file, and compiles the PDF. It needs python3 with numpy and
matplotlib, plus pdflatex with IEEEtran. `results/claims.csv` lists each
sourced claim with its link, supporting quote, date read, and how it was
read.
