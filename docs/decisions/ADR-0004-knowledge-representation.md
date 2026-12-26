# ADR-0004: Represent the ERP knowledge as a small RDF graph

Status: accepted, 26 December 2026 (Entry 3, Session 07). The Entry 3 brief calls this decision
"ADR 0001"; that number was already used for the holdout in Entry 2, so it is 0004 here.

## Context

The knowledge layer must answer three competency questions (`kg/competency.yaml`): a count over
orders, a cut-off product name resolved to its category reports, and orders with an invoice but
no shipping order. The notebook suggests 13 cut-off product names as the entity problem.

## Options considered

1. **Parsed tables plus an alias list (simpler).** pandas tables already exist. All three
   competency questions can be answered this way: the tests derive the expected answers from
   plain document text, without a graph.
2. **A string rule in the retriever (simplest).** Open the document that contains the exact
   product name, or the customer name and date. No stored knowledge.
3. **RDF graph with SHACL (chosen).** Hand-kept reference knowledge (77 products, 8 categories,
   3 shippers, 13 aliases) in `kg/reference.ttl`; orders, customers and reports regenerated
   from the documents.

## Schema

- **Classes and stable identifiers:** Product (product id), Category (category id), Customer
  (five-letter id), Shipper (shipper id), Order (order id), Document and StockReport (the
  `doc_id` used by the index and in citations).
- **Relationships:** product `inCategory` category; order `placedBy` customer, `contains`
  product, `shippedVia` shipper, `invoicedIn` / `shippedIn` document; report `covers` category
  and `lists` product.
- `lists` was added after CQ2's independent answer disagreed with the graph: the March 2018
  condiments report covers the category but has no row for that product.
- Contact names are left out. No competency question needs them.

## Decision

Option 3, for how the knowledge is maintained and not for its scores. On the frozen holdout
options 2 and 3 fix the same 30 questions and break none (`reports/entry3-comparison-kg-v1.0.json`).
The graph earns its place where a person edits knowledge: one alias on two products is rejected
by one shape, and one fingerprint covers the whole release. It also finds names from a list,
where the string rule depends on the question's exact template.

Cost: two dependencies (rdflib, pyshacl), about 250 lines of Python and 15,511 triples.

## Consequences

- The gate still scores the given pipeline. The knowledge-informed retriever is a measured
  alternative, not the champion.
- **Expected answers and holdout answers come from the same documents as the graph.** A perfect
  score shows that the links are right for this template, not that the knowledge is true.
- SHACL checks form. A product moved to the wrong but existing category passes (tested).
- The reference uses only documents before 2018-01-01; facts are rebuilt per month.
- **Reverse this decision** if, after a term of changes, no faulty edit was caught by a shape
  that a unique-key check on an alias table would have missed.
