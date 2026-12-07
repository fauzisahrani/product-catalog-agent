# Demo 3 — Graceful Error Handling

> **Execution Mode:** Live LLM

## Turn 1
**User:** Add -2 of P-0001 to my shortlist.

- **Tool Call:** `add_to_shortlist({"quantity": -2, "product_id": "P-0001"})`
- **Tool Output (`add_to_shortlist`):**
  ```json
  {"status": "invalid_quantity", "product_id": "P-0001", "quantity": -2, "message": "Invalid quantity '-2'. Quantity must be a positive whole number (>= 1)."}
  ```

**Assistant:**
The quantity must be a positive whole number of at least 1. Please provide a valid quantity to add product P-0001 to your shortlist.

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`0`

## Turn 2
**User:** Can you get details for product P-9999?

- **Tool Call:** `get_product_details({"product_id": "P-9999"})`
- **Tool Output (`get_product_details`):**
  ```json
  {"status": "not_found", "product_id": "P-9999", "message": "Product 'P-9999' was not found in the catalog. Please search for the product first to get a valid product ID."}
  ```

**Assistant:**
Product 'P-9999' was not found in the catalog. Please search for the product first using a valid name, SKU, or description to get a correct product ID.

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`0`
