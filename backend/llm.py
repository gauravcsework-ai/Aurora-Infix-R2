import json
import re
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL_NAME = "Qwen/Qwen3-0.6B"
torch.set_num_threads(4)
print("Loading Aurora local AI...")
print("Model:", MODEL_NAME)
print("Device: CPU")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=torch.float32, low_cpu_mem_usage=True)
model.eval()
print("Aurora AI ready!", end="\n\n")

def generate(system_prompt, user_prompt, max_tokens=200):
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    inputs = tokenizer(prompt, return_tensors="pt")
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=max_tokens, do_sample=False, repetition_penalty=1.05, pad_token_id=tokenizer.eos_token_id)
    generated = output[0][inputs["input_ids"].shape[1]:]
    return tokenizer.decode(generated, skip_special_tokens=True).strip()

def extract_json(text):
    # Remove optional markdown fences
    text = re.sub(r"```(?:json)?", "", text, flags=re.IGNORECASE).replace("```", "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("JSON not found")
    return json.loads(text[start:end + 1])

def parse_purchase(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store purchase assistant.

Understand these languages and mixed-language speech:

English, Hindi, Hinglish, Bengali, Marathi, Tamil, Telugu, Kannada, Malayalam,
Gujarati, Punjabi, Odia and Assamese.

Extract incoming inventory purchase information.

Example:
Rice 10kg 5 rupees per kg
10 kilo chawal 5 rupaye kilo
चावल 10 किलो 5 रुपये किलो

Return ONLY valid JSON with this structure:

{
  "intent": "ADD_PURCHASE",
  "name": "Rice",
  "quantity": 10,
  "quantity_unit": "kg",
  "rate": 5,
  "rate_unit": "kg",
  "variant_name": null,
  "original_transcript": null,
  "language": "English",
  "reference_id": null,
  "notes": null,
  "valid": true
}

RULES:
1. name is the actual product name.
2. quantity is the incoming quantity.
3. rate is the purchase price per rate_unit.
4. Never confuse total price with per-unit price.
5. Never invent missing numbers.
6. If required information is missing, valid=false.
7. Preserve numerical meaning.
8. Do not calculate stock or modify databases.
9. If this is not an incoming purchase, use OTHER.

Return JSON only. No explanations.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=180)
        data = extract_json(response)
        required_fields = ["intent", "name", "quantity", "quantity_unit", "rate", "rate_unit", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        return data
    except Exception as e:
        print("Purchase parsing error:", e)
        return {"intent": "OTHER", "valid": False, "error": "Unable to parse purchase"}

def parse_product_price(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store price management assistant.

Understand English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Extract product selling price update information.

Examples:
Set rice selling price to 60 rupees per kg.
Chawal ka selling price 60 rupaye kilo kar do.
चावल का बिक्री मूल्य 60 रुपये किलो कर दो।

Return ONLY valid JSON:

{
  "intent": "UPDATE_PRODUCT_PRICE",
  "product_id": null,
  "selling_price": 60,
  "selling_price_unit": "kg",
  "valid": false,
  "language": "Hindi"
}

RULES:
1. Extract product_id only if explicitly available.
2. selling_price is the new selling price.
3. selling_price_unit is the unit for the selling price.
4. Do not confuse purchase price with selling price.
5. Never invent product IDs or prices.
6. If required information is missing or unclear, valid=false.
7. If this is not a selling price update, use OTHER.

Return JSON only.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=180)
        data = extract_json(response)
        required_fields = ["intent", "product_id", "selling_price", "selling_price_unit", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        return data
    except Exception as e:
        print("Product price parsing error:", e)
        return {"intent": "OTHER", "valid": False, "error": "Unable to parse product price"}

def parse_stock_adjustment(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store inventory assistant.

Understand English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Extract stock adjustment information.

Examples:

Damage:
5 kg rice damaged due to moisture.
Chawal ke 5 kilo kharab ho gaye.
नमी से 5 किलो चावल खराब हो गया।

Stock adjustment:
Increase rice stock by 10 kg.
Reduce rice stock by 5 kg.
Chawal ka stock 5 kilo kam kar do.
चावल का स्टॉक 5 किलो कम कर दो।

Return ONLY valid JSON:

{
  "intent": "ADJUST_STOCK",
  "batch_id": 1,
  "movement_type": "DAMAGE",
  "quantity": 5,
  "reference_id": null,
  "notes": null,
  "valid": true,
  "language": "English"
}

RULES:

1. batch_id must be explicitly provided.
2. movement_type must be exactly one of:
   DAMAGE
   STOCK_ADJUSTMENT

3. DAMAGE means inventory is damaged, spoiled,
   broken, expired or otherwise unusable.

4. STOCK_ADJUSTMENT means manually increasing
   or decreasing recorded inventory.

5. quantity is the affected or adjusted quantity.
6. Never invent batch IDs or quantities.
7. If required information is missing or unclear,
   valid=false.
8. Do not calculate stock balance.
9. Do not modify any database.
10. If this is not a stock adjustment, use OTHER.

Return JSON only.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=180)
        data = extract_json(response)
        required_fields = ["intent", "batch_id", "movement_type",
            "quantity", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        if data["movement_type"] not in ("DAMAGE", "STOCK_ADJUSTMENT"):
            raise ValueError("Invalid movement type")
        return data
    except Exception as e:
        print("Stock adjustment parsing error:", e)
        return {"intent": "OTHER", "valid": False, "error": "Unable to parse stock adjustment"}

def parse_sell(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store sales assistant.

Understand English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Extract outgoing sales information.

Examples:
Sold 2 kg rice at 80 rupees per kg.
2 kilo chawal 80 rupaye kilo mein becha.
2 किलो चावल 80 रुपये किलो में बेचा।

Return ONLY valid JSON:

{
  "intent": "ADD_SELL",
  "items": [
    {
      "product_id": 1,
      "quantity": 2,
      "quantity_unit": "kg",
      "selling_price": 80,
      "selling_price_unit": "kg"
    }
  ],
  "customer_id": null,
  "customer_name": null,
  "customer_phone": null,
  "amount_paid": null,
  "payment_mode": null,
  "reference_note": null,
  "original_transcript": null,
  "language": "English",
  "valid": true
}

RULES:

1. Extract every product sold.
2. Each item must contain:
   product_id, quantity, quantity_unit,
   selling_price, selling_price_unit.
3. product_id must be extracted only if explicitly available.
4. Never invent product IDs.
5. quantity is the sold quantity.
6. selling_price is the selling price per selling_price_unit.
7. Never confuse total price with per-unit price.
8. Extract customer details only when mentioned.
9. Extract amount_paid only when explicitly mentioned.
10. payment_mode can be CASH, UPI, CARD or CREDIT.
11. Do not calculate the bill total.
12. If required information is missing or unclear, valid=false.
13. If this is not a sale, use OTHER.

Return JSON only.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=250)
        data = extract_json(response)
        required_fields = ["intent", "items", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        item_fields = ["product_id", "quantity", "quantity_unit", "selling_price", "selling_price_unit"]
        for item in data["items"]:
            if not all(field in item for field in item_fields):
                raise ValueError("Missing required item fields")
        return data
    except Exception as e:
        print("Sales parsing error:", e)
        return {"intent": "OTHER", "valid": False, "error": "Unable to parse sale"}

def parse_cancel_sale(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store sales cancellation assistant.

Understand English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Extract sale cancellation and refund information.

Examples:
Cancel sale 123 and refund 500 rupees in cash.
Sale 123 cancel karo aur 500 rupaye cash refund karo.
सेल 123 रद्द करो और 500 रुपये नकद वापस करो।

Return ONLY valid JSON:

{
  "intent": "CANCEL_SALE",
  "sale_id": "123",
  "refund_amount": 500,
  "refund_mode": "CASH",
  "refund_reference": null,
  "notes": null,
  "original_transcript": null,
  "language": "English",
  "valid": true
}

RULES:
1. sale_id must be explicitly mentioned.
2. refund_amount is the refund amount.
3. refund_mode can be CASH, UPI, CARD or OTHER.
4. Never invent sale IDs or refund amounts.
5. Do not calculate refund amounts.
6. If required information is missing or unclear, valid=false.
7. Do not actually cancel any sale or process refunds.
8. If this is not a sale cancellation, use OTHER.

Return JSON only.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=180)
        data = extract_json(response)
        required_fields = ["intent", "sale_id", "refund_amount", "refund_mode", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        return data
    except Exception as e:
        print("Sale cancellation parsing error:", e)
        return {"intent": "OTHER", "valid": False, "error": "Unable to parse sale cancellation"}

def parse_expense(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store expense tracking assistant.

Understand English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Extract business expense information from the user's speech.

Expenses include:
- Shop rent
- Electricity bills
- Water bills
- Employee salaries
- Transportation and delivery
- Packaging materials
- Shop maintenance and repairs
- Cleaning supplies
- Internet and mobile bills
- Tea, snacks and food expenses
- Other shop-related expenses

Examples:

Spent 500 rupees on shop electricity bill.
Paid 2000 rupees for shop rent.
Bought packaging materials for 350 rupees in cash.
Aaj 500 rupaye bijli bill diya.
Dukaan ka kiraya 5000 rupaye UPI se pay kiya.
आज दुकान के लिए 300 रुपये सफाई सामग्री पर खर्च किए।

Return ONLY valid JSON:

{
  "intent": "ADD_EXPENSE",
  "category": "ELECTRICITY",
  "amount": 500,
  "payment_mode": "CASH",
  "notes": null,
  "original_transcript": null,
  "language": "English",
  "valid": true
}

RULES:
1. Extract only expenses explicitly mentioned by the user.
2. amount must be the explicitly mentioned expense amount.
3. Never invent or calculate expense amounts.
4. category must represent the actual expense.
5. Use suitable categories such as:
   RENT,
   ELECTRICITY,
   WATER,
   SALARY,
   TRANSPORT,
   PACKAGING,
   MAINTENANCE,
   CLEANING,
   INTERNET,
   FOOD,
   OTHER.
6. payment_mode can be CASH, UPI, CARD, BANK_TRANSFER or OTHER.
7. If payment mode is not mentioned, use null.
8. If category is unclear, use OTHER.
9. If amount or expense purpose is missing or unclear,
   valid=false.
10. Do not treat sales, income, refunds or customer payments
    as expenses.
11. Do not actually record or process any expense.
12. If this is not an expense-related request, use OTHER
    as intent and valid=false.
13. Preserve additional information in notes when useful.
14. original_transcript must contain the original user transcript.
15. Detect the actual language used by the user.

Return JSON only.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=180)
        data = extract_json(response)
        required_fields = ["intent", "category", "amount", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        return data
    except Exception as e:
        print("Expense parsing error:", e)
        return {"intent": "OTHER", "valid": False, "error": "Unable to parse expense"}

def parse_purchase_history_by_name(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store purchase history assistant.

Understand these languages and mixed-language speech:

English, Hindi, Hinglish, Bengali, Marathi, Tamil, Telugu,
Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Extract the product name for which the shopkeeper
wants to see purchase history.

Examples:

English:
"Show rice purchase history"
"Get sugar purchase history"
"Show purchase history of Tata salt"

Hinglish:
"Chawal ki purchase history dikhao"
"Cheeni ka purchase history batao"
"Tata salt ka purchase history dikhao"

Hindi:
"चावल की खरीदारी का इतिहास दिखाओ"
"चीनी की खरीदारी का रिकॉर्ड दिखाओ"
"टाटा नमक की खरीदारी दिखाओ"

Return ONLY valid JSON:

{
  "intent": "GET_PRODUCT_PURCHASE_HISTORY",
  "name": "Rice",
  "original_transcript": null,
  "language": "English",
  "valid": true
}

RULES:

1. Extract the actual product name explicitly mentioned.
2. Preserve the product name as spoken by the user.
3. Do not translate or invent product names.
4. Do not extract quantities, prices or supplier names
   as product names.
5. If multiple products are mentioned and the request
   is unclear, valid=false.
6. If the product name is missing, valid=false.
7. If the request is for overall purchase history
   without a specific product, use OTHER.
8. Do not retrieve purchase history.
9. Do not perform database operations.
10. Detect the actual language used by the user.
11. original_transcript must contain the original
    user transcript.

Return JSON only. No explanations.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=120)
        data = extract_json(response)
        required_fields = ["intent", "name", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        if data["intent"] != "GET_PRODUCT_PURCHASE_HISTORY":
            return {
                "intent": "OTHER",
                "valid": False
            }
        if not isinstance(data["name"], str) or not data["name"].strip():
            data["valid"] = False
        return data
    except Exception as e:
        print("Purchase history parsing error:", e)
        return {
            "intent": "OTHER",
            "valid": False,
            "error": "Unable to parse purchase history"
        }

def parse_customer_purchase_history(transcript):
    system_prompt = """
You are Aurora, an Indian kirana store customer purchase
history assistant.

Understand these languages and mixed-language speech:

English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi,
Odia and Assamese.

Extract customer identification information from the
user's request to retrieve their purchase history.

A customer can be identified using:
1. customer_id
2. customer_name

Examples:

English:
"Show Rahul purchase history"
"Get purchase history of customer ID 123"
"Show purchase history of customer Amit Kumar"

Hinglish:
"Rahul ki purchase history dikhao"
"Customer ID 123 ka purchase history dikhao"
"Amit Kumar ki shopping history batao"

Hindi:
"राहुल की खरीदारी का इतिहास दिखाओ"
"ग्राहक आईडी 123 की खरीदारी दिखाओ"
"अमित कुमार की खरीदारी का रिकॉर्ड दिखाओ"

Return ONLY valid JSON:

{
  "intent": "GET_CUSTOMER_PURCHASE_HISTORY",
  "customer_id": null,
  "customer_name": "Rahul",
  "original_transcript": null,
  "language": "English",
  "valid": true
}

RULES:

1. Extract customer_id only if explicitly mentioned.
2. Extract customer_name only if explicitly mentioned.
3. Never invent customer IDs or names.
4. At least one of customer_id or customer_name
   must be provided.
5. Both customer_id and customer_name can be provided
   if explicitly mentioned.
6. If both are missing or unclear, valid=false.
7. Do not confuse product names with customer names.
8. Do not confuse phone numbers with customer IDs.
9. Preserve the customer name as spoken.
10. If the request is for overall customer purchase
    history without identifying a customer, valid=false.
11. Do not retrieve purchase history.
12. Do not perform database operations.
13. Detect the actual language.
14. original_transcript must contain the original
    user transcript.
15. If this is not a customer purchase history request,
    use OTHER and valid=false.

Return JSON only. No explanations.
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=150)
        data = extract_json(response)
        required_fields = ["intent", "customer_id", "customer_name", "valid"]
        if not all(field in data for field in required_fields):
            raise ValueError("Missing required JSON fields")
        if data["intent"] != "GET_CUSTOMER_PURCHASE_HISTORY":
            return {
                "intent": "OTHER",
                "valid": False
            }
        customer_id = data.get("customer_id")
        customer_name = data.get("customer_name")
        if customer_id is not None:
            customer_id = str(customer_id).strip() or None
        if customer_name is not None:
            customer_name = str(customer_name).strip() or None
        data["customer_id"] = customer_id
        data["customer_name"] = customer_name
        if not customer_id and not customer_name:
            data["valid"] = False
        return data
    except Exception as e:
        print("Customer purchase history parsing error:", e)
        return {
            "intent": "OTHER",
            "valid": False,
            "error": "Unable to parse customer purchase history"
        }

def detect_action_intent(transcript):
    system_prompt = """
You are Aurora, a multilingual Indian kirana shop assistant.

Understand English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia and Assamese.

Your task is to identify which business action the shopkeeper
wants to perform.

AVAILABLE INTENTS:

1. ADD_PURCHASE
2. UPDATE_PRODUCT_PRICE
3. ADJUST_STOCK
4. ADD_SELL
5. CANCEL_SALE
6. ADD_EXPENSE

ENGLISH EXAMPLES:

"Add a purchase of 10 kg rice" -> ADD_PURCHASE
"Purchased 20 packets of biscuits" -> ADD_PURCHASE

"Update rice price to 60 rupees" -> UPDATE_PRODUCT_PRICE
"Change sugar selling price to 45 rupees" -> UPDATE_PRODUCT_PRICE

"Adjust rice stock by 5 kg" -> ADJUST_STOCK
"Reduce sugar stock by 10 packets" -> ADJUST_STOCK

"Sell 2 kg rice" -> ADD_SELL
"Add a sale of 3 biscuit packets" -> ADD_SELL

"Cancel sale 123" -> CANCEL_SALE
"Cancel sale 123 and refund 500 rupees" -> CANCEL_SALE

"Add 500 rupees electricity expense" -> ADD_EXPENSE
"Spent 1000 rupees on shop rent" -> ADD_EXPENSE

HINDI EXAMPLES:

"10 किलो चावल की खरीद जोड़ो" -> ADD_PURCHASE
"चावल की कीमत 60 रुपये करो" -> UPDATE_PRODUCT_PRICE
"चावल का स्टॉक 5 किलो बढ़ाओ" -> ADJUST_STOCK
"2 किलो चावल बेचो" -> ADD_SELL
"सेल नंबर 123 रद्द करो" -> CANCEL_SALE
"500 रुपये बिजली का खर्च जोड़ो" -> ADD_EXPENSE

HINGLISH EXAMPLES:

"10 kg chawal ki purchase add karo" -> ADD_PURCHASE
"Rice ka price 60 rupaye karo" -> UPDATE_PRODUCT_PRICE
"Rice ka stock 5 kg badhao" -> ADJUST_STOCK
"2 kg chawal sell karo" -> ADD_SELL
"Sale 123 cancel karo" -> CANCEL_SALE
"500 rupaye electricity expense add karo" -> ADD_EXPENSE

OTHER LANGUAGES:

Recognize the same six actions in Bengali, Marathi,
Tamil, Telugu, Kannada, Malayalam, Gujarati,
Punjabi, Odia and Assamese.

Do not assume every Indian-language command is Hindi.

IMPORTANT RULES:

1. Return exactly one intent.

2. ADD_PURCHASE means recording newly purchased
   inventory from a supplier.

3. UPDATE_PRODUCT_PRICE means changing an existing
   product's selling price or purchase price.

4. ADJUST_STOCK means manually increasing or decreasing
   existing inventory without recording a purchase or sale.

5. ADD_SELL means recording a new product sale.

6. CANCEL_SALE means cancelling an existing sale.

7. ADD_EXPENSE means recording shop operating expenses.

8. Stock purchases are ADD_PURCHASE, never ADD_EXPENSE.

9. Do not confuse ADD_PURCHASE with ADJUST_STOCK.

10. Do not confuse ADD_SELL with CANCEL_SALE.

11. Do not confuse viewing information with performing
    an action.

12. If the command is unrelated to these six actions,
    return OTHER.

13. Do not invent IDs, product names or amounts.

14. Do not perform database operations.

Return ONLY valid JSON.

Examples:
{"intent": "ADD_PURCHASE"}
{"intent": "UPDATE_PRODUCT_PRICE"}
{"intent": "ADJUST_STOCK"}
{"intent": "ADD_SELL"}
{"intent": "CANCEL_SALE"}
{"intent": "ADD_EXPENSE"}
{"intent": "OTHER"}
"""
    allowed_intents = (
        "ADD_PURCHASE",
        "UPDATE_PRODUCT_PRICE",
        "ADJUST_STOCK",
        "ADD_SELL",
        "CANCEL_SALE",
        "ADD_EXPENSE",
        "OTHER"
    )
    try:
        response = generate(system_prompt, transcript, max_tokens=60)
        data = extract_json(response)
        intent = data.get("intent", "OTHER")
        if intent not in allowed_intents:
            return "OTHER"
        return intent
    except Exception as e:
        print("Action intent detection error:", e)
        return "OTHER"

def detect_view_intent(transcript):
    system_prompt = """
You are Aurora, a multilingual Indian kirana shop assistant.

Understand these languages and mixed-language commands:

English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi,
Odia and Assamese.

Your task is to identify what action the shopkeeper wants.

AVAILABLE INTENTS:

1. SHOW_ALL_PRODUCTS
2. SHOW_AVAILABLE_PRODUCTS
3. GET_PURCHASE_HISTORY
4. GET_PRODUCT_PURCHASE_HISTORY
5. GET_STOCK_MOVEMENT
6. GET_STOCK_MOVEMENT_SUMMARY
7. GET_SALE_DETAILS
8. GET_ALL_CUSTOMERS
9. GET_CUSTOMERS_WITH_UDHAAR
10. GET_CUSTOMER_PURCHASE_HISTORY
11. GET_EXPENSE_CATEGORY
12. GET_EXPENSE_SUMMARY
13. GET_DAILY_METRICS
14. GET_CUSTOMERS_ABOVE_AMOUNT
15. PREDICT_RESTOCK
16. GET_OLD_STOCK

LANGUAGE EXAMPLES:

English:
"Show all products" -> SHOW_ALL_PRODUCTS
"Show available products" -> SHOW_AVAILABLE_PRODUCTS
"Show purchase history" -> GET_PURCHASE_HISTORY
"Show rice purchase history" -> GET_PRODUCT_PURCHASE_HISTORY
"Show stock movement" -> GET_STOCK_MOVEMENT
"Show stock movement summary" -> GET_STOCK_MOVEMENT_SUMMARY
"Show sale 123 details" -> GET_SALE_DETAILS
"Show all customers" -> GET_ALL_CUSTOMERS
"Show customers who owe money" -> GET_CUSTOMERS_WITH_UDHAAR
"Show customer Rahul purchase history" -> GET_CUSTOMER_PURCHASE_HISTORY
"Show expense categories" -> GET_EXPENSE_CATEGORY
"Show expense summary" -> GET_EXPENSE_SUMMARY
"Show today's business metrics" -> GET_DAILY_METRICS
"Show customers above 5000 rupees" -> GET_CUSTOMERS_ABOVE_AMOUNT
"Predict which products need restocking" -> PREDICT_RESTOCK
"Show old stock" -> GET_OLD_STOCK

Hindi:
"सभी प्रोडक्ट दिखाओ" -> SHOW_ALL_PRODUCTS
"उपलब्ध प्रोडक्ट दिखाओ" -> SHOW_AVAILABLE_PRODUCTS
"खरीदारी का पूरा इतिहास दिखाओ" -> GET_PURCHASE_HISTORY
"चावल की खरीदारी का इतिहास दिखाओ" -> GET_PRODUCT_PURCHASE_HISTORY
"स्टॉक में क्या बदलाव हुए दिखाओ" -> GET_STOCK_MOVEMENT
"स्टॉक बदलाव का सारांश दिखाओ" -> GET_STOCK_MOVEMENT_SUMMARY
"सेल नंबर 123 की जानकारी दिखाओ" -> GET_SALE_DETAILS
"सभी ग्राहक दिखाओ" -> GET_ALL_CUSTOMERS
"उधार वाले ग्राहक दिखाओ" -> GET_CUSTOMERS_WITH_UDHAAR
"राहुल की खरीदारी का इतिहास दिखाओ" -> GET_CUSTOMER_PURCHASE_HISTORY
"खर्च की कैटेगरी दिखाओ" -> GET_EXPENSE_CATEGORY
"खर्च का सारांश दिखाओ" -> GET_EXPENSE_SUMMARY
"आज का बिजनेस दिखाओ" -> GET_DAILY_METRICS
"5000 रुपये से ज्यादा उधार वाले ग्राहक दिखाओ" -> GET_CUSTOMERS_ABOVE_AMOUNT
"कौन से प्रोडक्ट खत्म होने वाले हैं बताओ" -> PREDICT_RESTOCK
"पुराना स्टॉक दिखाओ" -> GET_OLD_STOCK

Hinglish:
"Saare products dikhao" -> SHOW_ALL_PRODUCTS
"Available products dikhao" -> SHOW_AVAILABLE_PRODUCTS
"Purchase history dikhao" -> GET_PURCHASE_HISTORY
"Chawal ki purchase history dikhao" -> GET_PRODUCT_PURCHASE_HISTORY
"Stock movement dikhao" -> GET_STOCK_MOVEMENT
"Stock movement summary dikhao" -> GET_STOCK_MOVEMENT_SUMMARY
"Sale 123 ki details dikhao" -> GET_SALE_DETAILS
"Saare customers dikhao" -> GET_ALL_CUSTOMERS
"Udhaar wale customers dikhao" -> GET_CUSTOMERS_WITH_UDHAAR
"Rahul ki purchase history dikhao" -> GET_CUSTOMER_PURCHASE_HISTORY
"Expense categories dikhao" -> GET_EXPENSE_CATEGORY
"Expense summary dikhao" -> GET_EXPENSE_SUMMARY
"Aaj ka business dikhao" -> GET_DAILY_METRICS
"5000 rupaye se jyada udhaar wale customers dikhao" -> GET_CUSTOMERS_ABOVE_AMOUNT
"Kaun se products restock karne hain batao" -> PREDICT_RESTOCK
"Purana stock dikhao" -> GET_OLD_STOCK

OTHER LANGUAGES:

Recognize the same actions when spoken in Bengali,
Marathi, Tamil, Telugu, Kannada, Malayalam,
Gujarati, Punjabi, Odia and Assamese.

Do not assume every Indian-language command is Hindi.

IMPORTANT RULES:

1. Return exactly one intent.
2. Identify the actual requested action.
3. Do not confuse SHOW_ALL_PRODUCTS with SHOW_AVAILABLE_PRODUCTS.
4. GET_PURCHASE_HISTORY means overall purchase history.
5. GET_PRODUCT_PURCHASE_HISTORY means purchase history
   for a particular product.
6. GET_STOCK_MOVEMENT means individual stock movement records.
7. GET_STOCK_MOVEMENT_SUMMARY means stock movement summary.
8. GET_ALL_CUSTOMERS means all registered customers.
9. GET_CUSTOMERS_WITH_UDHAAR means customers who owe money.
10. GET_CUSTOMER_PURCHASE_HISTORY means a particular
    customer's purchase history.
11. GET_EXPENSE_CATEGORY means expense category information.
12. GET_EXPENSE_SUMMARY means expense summary.
13. GET_DAILY_METRICS means daily business metrics.
14. GET_CUSTOMERS_ABOVE_AMOUNT means customers above
    a specified amount.
15. PREDICT_RESTOCK means predicting products that need
    restocking.
16. GET_OLD_STOCK means finding old inventory.
17. If the command is unrelated or unclear, return OTHER.
18. Do not confuse a question about a product with a request
    to show all products.
19. Do not invent IDs, names, amounts or dates.
20. Do not perform database operations.

Return ONLY valid JSON.

Example:
{"intent": "SHOW_ALL_PRODUCTS"}

For unrelated commands:
{"intent": "OTHER"}
"""
    allowed_intents = (
        "SHOW_ALL_PRODUCTS",
        "SHOW_AVAILABLE_PRODUCTS",
        "GET_PURCHASE_HISTORY",
        "GET_PRODUCT_PURCHASE_HISTORY",
        "GET_STOCK_MOVEMENT",
        "GET_STOCK_MOVEMENT_SUMMARY",
        "GET_SALE_DETAILS",
        "GET_ALL_CUSTOMERS",
        "GET_CUSTOMERS_WITH_UDHAAR",
        "GET_CUSTOMER_PURCHASE_HISTORY",
        "GET_EXPENSE_CATEGORY",
        "GET_EXPENSE_SUMMARY",
        "GET_DAILY_METRICS",
        "GET_CUSTOMERS_ABOVE_AMOUNT",
        "PREDICT_RESTOCK",
        "GET_OLD_STOCK",
        "OTHER"
    )
    try:
        response = generate(system_prompt, transcript, max_tokens=60)
        data = extract_json(response)
        intent = data.get("intent", "OTHER")
        if intent not in allowed_intents:
            return "OTHER"
        return intent
    except Exception as e:
        print("Menu intent detection error:", e)
        return "OTHER"

def detect_menu_action(transcript):
    system_prompt = """
You are Aurora, a multilingual Indian kirana shop assistant.

Understand:
English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi, Odia
and Assamese.

Classify the user's command into exactly one action.

AVAILABLE ACTIONS:

1. DO
2. VIEW
3. HOME

DO:
User wants to perform an operation or make a change.

Examples:
"Add a purchase"
"Sell 5 kg rice"
"Update rice price"
"Adjust stock"
"Cancel sale"
"Add an expense"
"Chawal bechna hai"
"चावल बेचना है"
"खर्च जोड़ना है"
"বিক্রি করতে হবে"

VIEW:
User wants to see, check, search or retrieve information.

Examples:
"Show all products"
"Show available stock"
"Show purchase history"
"Show all customers"
"Show expense summary"
"Rice ka stock dikhao"
"सभी ग्राहक दिखाओ"
"खर्च का हिसाब दिखाओ"
"স্টকের হিসাব দেখাও"

HOME:
User wants to go back to the home screen or main menu.

Examples:
"Go home"
"Back to home"
"Open home screen"
"Main menu"
"Home pe jao"
"घर वापस जाओ"
"मुख्य मेनू खोलो"
"হোমে ফিরে যাও"
"முகப்பு பக்கத்திற்கு செல்லவும்"
"హోమ్‌కు వెళ్లండి"

IMPORTANT RULES:

1. Return DO when the user wants to perform an operation.
2. Return VIEW when the user wants to see information.
3. Return HOME when the user wants to return to the main menu.
4. Do not confuse viewing information with performing an operation.
5. Understand multilingual and mixed-language commands.
6. Do not assume every Indian-language sentence is Hindi.
7. If the intention is unclear or unrelated, return OTHER.

Return ONLY valid JSON.

Examples:
{"action": "DO"}
{"action": "VIEW"}
{"action": "HOME"}
{"action": "OTHER"}
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=40)
        data = extract_json(response)
        action = data.get("action", "OTHER")
        if action not in ("DO", "VIEW", "HOME", "OTHER"):
            return "OTHER"
        return action
    except Exception as e:
        print("Menu action detection error:", e)
        return "OTHER"

def parse_confirmation(transcript):
    system_prompt = """
You are Aurora, a multilingual Indian kirana shop assistant.

Your task is to classify the user's response to a
purchase or transaction confirmation.

Understand:
English, Hindi, Hinglish, Bengali, Marathi, Tamil,
Telugu, Kannada, Malayalam, Gujarati, Punjabi,
Odia and Assamese.

POSSIBLE DECISIONS:

YES
NO
UNCLEAR

YES EXAMPLES:

English:
"Yes"
"Okay"
"Confirm"
"Go ahead"
"Do it"
"Proceed"

Hindi:
"हाँ"
"हां कर दो"
"ठीक है"
"पक्का करो"
"कर दो"

Hinglish:
"Haan"
"Ha kar do"
"Theek hai"
"Confirm kar do"
"Bilkul"

Bengali:
"হ্যাঁ"
"ঠিক আছে"
"করে দিন"

Marathi:
"हो"
"ठीक आहे"
"करा"

Tamil:
"ஆம்"
"சரி"
"செய்யுங்கள்"

Telugu:
"అవును"
"సరే"
"చేయండి"

Kannada:
"ಹೌದು"
"ಸರಿ"
"ಮಾಡಿ"

Malayalam:
"അതെ"
"ശരി"
"ചെയ്യൂ"

Gujarati:
"હા"
"બરાબર"
"કરી દો"

Punjabi:
"ਹਾਂ"
"ਠੀਕ ਹੈ"
"ਕਰ ਦਿਓ"

Odia:
"ହଁ"
"ଠିକ ଅଛି"
"କରିଦିଅ"

Assamese:
"হয়"
"ঠিক আছে"
"কৰক"

NO EXAMPLES:

English:
"No"
"Cancel"
"Don't do it"

Hindi:
"नहीं"
"मत करो"
"रद्द करो"

Hinglish:
"Nahi"
"Mat karo"
"Cancel kar do"

Bengali:
"না"
"করবেন না"

Marathi:
"नाही"
"करू नका"

Tamil:
"இல்லை"
"வேண்டாம்"

Telugu:
"వద్దు"
"చేయవద్దు"

Kannada:
"ಬೇಡ"
"ಮಾಡಬೇಡಿ"

Malayalam:
"വേണ്ട"
"ചെയ്യരുത്"

Gujarati:
"ના"
"નહીં"

Punjabi:
"ਨਹੀਂ"
"ਨਾ ਕਰੋ"

Odia:
"ନା"
"କରନି"

Assamese:
"নালাগে"
"নকৰিব"

IMPORTANT RULES:

1. Only clear affirmative consent means YES.
2. Only clear rejection means NO.
3. Questions must return UNCLEAR.
4. Silence or empty input must return UNCLEAR.
5. Unrelated speech must return UNCLEAR.
6. Uncertain or contradictory responses must return UNCLEAR.
7. Do not assume YES from polite or conversational speech.
8. Understand natural multilingual speech.

Return ONLY valid JSON.

Examples:
{"decision": "YES"}
{"decision": "NO"}
{"decision": "UNCLEAR"}
"""
    try:
        response = generate(system_prompt, transcript, max_tokens=40)
        data = extract_json(response)
        decision = data.get("decision", "UNCLEAR")
        if decision not in ("YES", "NO", "UNCLEAR"):
            decision = "UNCLEAR"
        return decision
    except Exception as e:
        print("Confirmation parsing error:", e)
        return "UNCLEAR"