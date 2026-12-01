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
[{'type': 'text', 'text': 'The quantity must be a positive whole number (at least 1). Please specify a valid quantity for product P-0001 that you would like to add to your shortlist.', 'extras': {'signature': 'EqMBCqABAVjVB3ttvhiD4QeztHHmZsS/DkJBsKeTCVnlvlau2fZd0mSiHxLcaxMnqor2EzNVW9d2fIvph9kDuJQ7+ikb6NMxr+vlC787TF1YfzVWsGEGrh7u2tTjC0f3samJlcG4i3mHzt4DJb9T8LrKzFA5MEUuLsf8slB6LoznlAWxCc9gFpfoPecTkznM3BvEiKu1p8i+cgNIZ+VVmoOz5OMxqw=='}}]

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`0`

## Turn 2
**User:** Can you get details for product P-9999?

- **Tool Call:** `get_product_details({"product_id": "P-9999"})`
- **Tool Output (`get_product_details`):**
  ```json
  {"status": "not_found", "product_id": "P-9999", "message": "Product 'P-9999' was not found in the catalog. Please search for the product first to get a valid product ID."}
  ```

**Assistant:**
[{'type': 'text', 'text': "Product 'P-9999' was not found in the catalog. Please try searching for a product by name, SKU/code, or description to find a valid product ID.", 'extras': {'signature': 'EqQBCqEBAVjVB3s6lBlXedJyLvda1+Btt55YQoelp7SbSmRTYa1a+eOJYUwv7MOFAupZUCAy6D6oR09WuOvFktniPDxzNf3SmJgpzf91BK/cE9wzXsKO90LGsjA9+gjapO2lc1iOo/ToGIVsm6r5J8HmCg30016jnttnn0ttar0cILaYPZj+eIuNepSm8WHEDjFxBSa8zh+cs14Ds307BP9FIlB1qmo='}}]

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`0`
