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
[{'type': 'text', 'text': 'I have added 2 of product P-0001 (Hex Bolt M12 x 50mm) to your shortlist. \n\nHere is your current shortlist:\n- **Hex Bolt M12 x 50mm** (P-0001): 2 PCS @ MYR 1.85 each — Subtotal: MYR 3.70\n\n**Running Total:** MYR 3.70', 'extras': {'signature': 'EqMBCqABAVjVB3sCoaLFr0kqi5NrDc5J2L5COMvadIwgAUn5j/ScPtob+3RWTG+Y4tAmkhS88jbqUOSSsNg8cl21Suxa2BWPiXjmbKcOgWJ/ynadiZc9UeGUPq114mH3DEZEhjtvFz1lmOz8cOG6Utsim1Ymz+L11qB3OtfN1OfEq/M5ROkydZ3pMKooHiOLGLymSD3+FHbmAjQl27Ql9JzPkLL4pA=='}}]

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`1`

## Turn 2
**User:** Actually, add 3 more of P-0001 and 1 of P-0011.

- **Tool Call:** `add_to_shortlist({"product_id": "P-0001", "quantity": 3})`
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
[{'type': 'text', 'text': 'I have added 3 more of P-0001 (Hex Bolt M12 x 50mm) and 1 of P-0011 (PVC Cable 2.5mm) to your shortlist.\n\nHere is your updated shortlist:\n- **Hex Bolt M12 x 50mm** (P-0001): 5 PCS @ MYR 1.85 each — Subtotal: MYR 9.25\n- **PVC Cable 2.5mm** (P-0011): 1 MTR @ MYR 1.75 each — Subtotal: MYR 1.75\n\n**Running Total:** MYR 11.00', 'extras': {'signature': 'EqQBCqEBAVjVB3tobr9vs/iSHTiSSPJaIjb4/SyXCg1tCBDWrDGCQqIIQZm1z36ClaKTm/DIQgtqO0gZCzhG5nTljTjqoKlHurvtblCSp8TncaWPfKxMeH51W6RU5T3vF34d9jy7v+szVDlIC3LZCRH8TPd9MUZ0Fk5DGcF94E66/7oSNuh1moW1XTi8zI2Q2S0QzFhixPUBvihGOJsUVcIPuCOaJEA='}}]

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`2`

## Turn 3
**User:** Show me my shortlist and total.

- **Tool Call:** `get_shortlist({})`
- **Tool Output (`get_shortlist`):**
  ```json
  {"status": "ok", "item_count": 2, "items": [{"id": "P-0001", "code": "FST-HB-M12X50", "name": "Hex Bolt M12 x 50mm", "quantity": 5, "uom": "PCS", "unit_price": 1.85, "subtotal": 9.25}, {"id": "P-0011", "code": "CBL-PVC-25 ", "name": "PVC Cable 2.5mm", "quantity": 1, "uom": "MTR", "unit_price": 1.75, "subtotal": 1.75}], "running_total": 11.0, "currency": "MYR"}
  ```

**Assistant:**
[{'type': 'text', 'text': 'Here is your current shortlist:\n\n- **Hex Bolt M12 x 50mm** (P-0001): 5 PCS @ MYR 1.85 each — Subtotal: MYR 9.25\n- **PVC Cable 2.5mm** (P-0011): 1 MTR @ MYR 1.75 each — Subtotal: MYR 1.75\n\n**Running Total:** MYR 11.00', 'extras': {'signature': 'EqQBCqEBAVjVB3vUmByqlpFypkJQgNfY5lRXxnMkrjlLyWUz3yzYqo1Ah8JiEn1nzSz3Szi7Ar3UtaywF/170sukiB3PXRxeRTrbkQVBjYiUSwLaFtiSLXVT8EjkpgScxlQnXUyiTdX9GJJkWTLP6jW02J3P8mNJczUDQ876gRYjLJCti2cjhz7gdWo6PlYwVRgCVb5HewEvn7zqKC8Y1A5EnAzJ6Y8='}}]

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`2`
