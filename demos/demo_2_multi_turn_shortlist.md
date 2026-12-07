# Demo 2 — Multi-Turn Shortlist & Quantity Merging

> **Execution Mode:** Live LLM

## Turn 1
**User:** Add 2 of P-0001 to my shortlist.

- **Tool Call:** `add_to_shortlist({"product_id": "P-0001", "quantity": 2})`
- **Tool Output (`add_to_shortlist`):**
  ```json
  {"status": "added", "item": {"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12 x 50mm", "unit_price": 1.85, "currency": "MYR", "uom": "PCS", "quantity": 2}, "message": "Added 2 x Hex Bolt M12 x 50mm (P-0001) to shortlist."}
  ```
- **Tool Call:** `get_shortlist({})`
- **Tool Output (`get_shortlist`):**
  ```json
  {"status": "ok", "item_count": 1, "items": [{"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12 x 50mm", "quantity": 2, "uom": "PCS", "unit_price": 1.85, "subtotal": 3.7}], "running_total": 3.7, "currency": "MYR"}
  ```

**Assistant:**
I have added 2 of **Hex Bolt M12 x 50mm** (P-0001) to your shortlist.

### Current Shortlist
- **Hex Bolt M12 x 50mm** (P-0001): 2 PCS @ MYR 1.85 = MYR 3.70

**Running Total:** MYR 3.70

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`1`

## Turn 2
**User:** Actually, add 3 more of P-0001 and 1 of P-0011.

- **Tool Call:** `add_to_shortlist({"quantity": 3, "product_id": "P-0001"})`
- **Tool Output (`add_to_shortlist`):**
  ```json
  {"status": "added", "item": {"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12 x 50mm", "unit_price": 1.85, "currency": "MYR", "uom": "PCS", "quantity": 3}, "message": "Added 3 x Hex Bolt M12 x 50mm (P-0001) to shortlist."}
  ```
- **Tool Call:** `add_to_shortlist({"quantity": 1, "product_id": "P-0011"})`
- **Tool Output (`add_to_shortlist`):**
  ```json
  {"status": "added", "item": {"id": "P-0011", "code": "CBL-PVC-25 ", "name": "PVC Cable 2.5mm", "unit_price": 1.75, "currency": "MYR", "uom": "MTR", "quantity": 1}, "message": "Added 1 x PVC Cable 2.5mm (P-0011) to shortlist."}
  ```
- **Tool Call:** `get_shortlist({})`
- **Tool Output (`get_shortlist`):**
  ```json
  {"status": "ok", "item_count": 2, "items": [{"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12 x 50mm", "quantity": 5, "uom": "PCS", "unit_price": 1.85, "subtotal": 9.25}, {"id": "P-0011", "code": "CBL-PVC-25 ", "name": "PVC Cable 2.5mm", "quantity": 1, "uom": "MTR", "unit_price": 1.75, "subtotal": 1.75}], "running_total": 11.0, "currency": "MYR"}
  ```

**Assistant:**
I have updated your shortlist: added 3 more of P-0001 (bringing the total to 5)
 and 1 of P-0011.

### Current Shortlist
- **Hex Bolt M12 x 50mm** (P-0001): 5 PCS @ MYR 1.85 = MYR 9.25
- **PVC Cable 2.5mm** (P-0011): 1 MTR @ MYR 1.75 = MYR 1.75

**Running Total:** MYR 11.00

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`2`

## Turn 3
**User:** Show me my shortlist and total.

- **Tool Call:** `get_shortlist({})`
- **Tool Output (`get_shortlist`):**
  ```json
  {"status": "ok", "item_count": 2, "items": [{"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12 x 50mm", "quantity": 5, "uom": "PCS", "unit_price": 1.85, "subtotal": 9.25}, {"id": "P-0011", "code": "CBL-PVC-25 ", "name": "PVC Cable 2.5mm", "quantity": 1, "uom": "MTR", "unit_price": 1.75, "subtotal": 1.75}], "running_total": 11.0, "currency": "MYR"}
  ```

**Assistant:**
Here is your current shortlist:

### Current Shortlist
- **Hex Bolt M12 x 50mm** (P-0001): 5 PCS @ MYR 1.85 = MYR 9.25
- **PVC Cable 2.5mm** (P-0011): 1 MTR @ MYR 1.75 = MYR 1.75

**Running Total:** MYR 11.00

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`2`
