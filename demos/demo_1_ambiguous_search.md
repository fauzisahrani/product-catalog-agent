# Demo 1 — Ambiguous Search & Tool-Owned Clarification Flow

> **Execution Mode:** Live LLM

## Turn 1
**User:** I'm looking for a cable.

- **Tool Call:** `search_products({"query": "cable"})`
- **Tool Output (`search_products`):**
  ```json
  {"status": "needs_clarification", "query": "cable", "question": "Multiple products matched 'cable'. Which product would you like?\n1. PVC Cable 2.5mm (ID: P-0011, SKU: CBL-PVC-25 , Price: 1.75 MYR)\n2. PVC Cable 1.5mm (ID: P-0010, SKU: CBL-PVC-15, Price: 1.1 MYR)\n3. Cable Lug 2.5mm (ID: P-0021, SKU: CBL-LUG-25, Price: 0.22 MYR)\n4. Cable Gland PG16 (ID: P-0018, SKU: CBL-GLD-PG16-BR, Price: 1.55 MYR)\n5. Cable Gland PG16 (ID: P-0017, SKU: CBL-GLD-PG16, Price: 1.3 MYR)", "candidates": [{"id": "P-0011", "code": "CBL-PVC-25 ", "name": "PVC Cable 2.5mm", "category": "Cables & Wiring", "price": 1.75, "currency": "MYR", "uom": "MTR", "stock": 2600, "description": "Single core PVC insulated copper cable, 2.5 sq mm, 450/750V.", "rank": 1, "score": 0.8231}, {"id": "P-0010", "code": "CBL-PVC-15", "name": "PVC Cable 1.5mm", "category": "Cables & Wiring", "price": 1.1, "currency": "MYR", "uom": "MTR", "stock": 3000, "description": "Single core PVC insulated copper cable, 1.5 sq mm, 450/750V.", "rank": 2, "score": 0.8168}, {"id": "P-0021", "code": "CBL-LUG-25", "name": "Cable Lug 2.5mm", "category": "Cables & Wiring", "price": 0.22, "currency": "MYR", "uom": "PCS", "stock": 3200, "description": "Tinned copper ring terminal lug to suit 2.5 sq mm cable.", "rank": 3, "score": 0.8088}, {"id": "P-0018", "code": "CBL-GLD-PG16-BR", "name": "Cable Gland PG16", "category": "Cables & Wiring", "price": 1.55, "currency": "MYR", "uom": "PCS", "stock": 350, "description": "Brass cable gland, PG16 thread, nickel plated, IP68.", "rank": 4, "score": 0.8082}, {"id": "P-0017", "code": "CBL-GLD-PG16", "name": "Cable Gland PG16", "category": "Cables & Wiring", "price": 1.3, "currency": "MYR", "uom": "PCS", "stock": 700, "description": "Nylon cable gland, PG16 thread, IP68 when correctly torqued.", "rank": 5, "score": 0.8062}]}
  ```

**Assistant:**
[{'type': 'text', 'text': "Multiple products matched 'cable'. Which product would you like?\n1. PVC Cable 2.5mm (ID: P-0011, SKU: CBL-PVC-25 , Price: 1.75 MYR)\n2. PVC Cable 1.5mm (ID: P-0010, SKU: CBL-PVC-15, Price: 1.1 MYR)\n3. Cable Lug 2.5mm (ID: P-0021, SKU: CBL-LUG-25, Price: 0.22 MYR)\n4. Cable Gland PG16 (ID: P-0018, SKU: CBL-GLD-PG16-BR, Price: 1.55 MYR)\n5. Cable Gland PG16 (ID: P-0017, SKU: CBL-GLD-PG16, Price: 1.3 MYR)", 'extras': {'signature': 'EqMBCqABAVjVB3uNOonlk3cm9FW9c96uoC1XQw3HsfW2abypBvMhdZIcbjAjo7bBbfuHxU62/IaG9vpsAVpuzohmQCYtd99yqwnTb3BUrTYCX4CaTn6GMBvJyZdgrWLFk5AXEPJ8vDMF3oH6xQ0llFREK0815M8A3b0XrbQ6Ddpc5tuZ2hW59JVEMojIjv8yCzCYJcdOCXJmnSosE0f9yFgIxTluow=='}}]

**State Snapshot:** `selected_product`=`None`, `shortlist_count`=`0`

## Turn 2
**User:** I'll go with P-0011.

- **Tool Call:** `get_product_details({"product_id": "P-0011"})`
- **Tool Output (`get_product_details`):**
  ```json
  {"status": "ok", "product": {"id": "P-0011", "code": "CBL-PVC-25 ", "name": "PVC Cable 2.5mm", "category": "Cables & Wiring", "price": 1.75, "currency": "MYR", "uom": "MTR", "stock": 2600, "description": "Single core PVC insulated copper cable, 2.5 sq mm, 450/750V."}}
  ```

**Assistant:**
[{'type': 'text', 'text': 'Here are the details for **PVC Cable 2.5mm**:\n- **SKU/Code:** CBL-PVC-25 \n- **Category:** Cables & Wiring\n- **Description:** Single core PVC insulated copper cable, 2.5 sq mm, 450/750V.\n- **Price:** 1.75 MYR per MTR\n- **Stock:** 2,600 MTR available', 'extras': {'signature': 'EqQBCqEBAVjVB3tN3gxOxYSoV4ssL7JI1Blkc2MEJhxJizu66rMTD83+iyIxFlV6tSf2SBc/xl3QXQiKp3S/xIDhU8vB0l72+u1lnnBkaz7VglhjhbwY9p1mPtHfhjMJrJ0E8AAx7ZR1QBIVYoDgAaE3DY9ezCoe/ha0NEPZlMDhKPgo+YRYGIRoY/9Ct5wVWjzpKFAzbcEsTx+K/j9WGXtMXurLK0M='}}]

**State Snapshot:** `selected_product`=`P-0011`, `shortlist_count`=`0`
