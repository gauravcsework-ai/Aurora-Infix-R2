import json
import voice
import llm
import unit_converter
import database

DB = "data/aurora_stock.db"

def do_add_purchase(transcript):
    data = llm.parse_purchase(transcript)
    if data.get("intent") != "ADD_PURCHASE":
        return {
            "success": False,
            "message": "I could not identify a stock purchase."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Purchase details are unclear. Please repeat."
        }
    try:
        data["quantity"], data["quantity_unit"] = unit_converter.convert_to_base(data["quantity"], data["quantity_unit"])
        data["rate"], data["quantity_unit"] = unit_converter.convert_price_rate(data["rate"], data["rate_unit"])
        database.add_purchase(
            DB,
            name=data["name"],
            quantity=data["quantity"],
            quantity_unit=data["quantity_unit"],
            rate=data["rate"],
            rate_unit=data["rate_unit"],
            variant_name=data["variant_name"],
            original_transcript=data["original_transcript"],
            language=data["language"],
            reference_id=data["reference_id"],
            notes=data["notes"]
        )
        return {
            "success": True,
            "message": "Purchase added successfully."
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_product_price(transcript):
    data = llm.parse_product_price(transcript)
    if data.get("intent") != "UPDATE_PRODUCT_PRICE":
        return {
            "success": False,
            "message": "I could not identify a product update."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Product details are unclear. Please repeat."
        }
    try:
        data["selling_price"], data["selling_price_unit"] = unit_converter.convert_price_rate(data["selling_price"], data["selling_price_unit"])
        database.update_selling_price(
            DB,
            product_id=data["product_id"],
            selling_price=data["selling_price"],
            selling_price_unit=data["selling_price_unit"],
            language=data["language"]
        )
        return {
            "success": True,
            "message": "Product updated succesfully."
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_stock_adjustment(transcript):
    data = llm.parse_stock_adjustment(transcript)
    if data.get("intent") != "ADJUST_STOCK":
        return {
            "success": False,
            "message": "I could not identify a product update."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Product details are unclear. Please repeat."
        }
    try:
        database.adjust_stock(
            DB,
            batch_id=data["batch_id"],
            movement_type=data["movement_type"],
            quantity=data["quantity"],
            reference_id=data["reference_id"],
            notes=data["notes"]
        )
        return {
            "success": True,
            "message": "Stock adjusted succesfully."
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_sell(transcript):
    data = llm.parse_sell(transcript)
    if data.get("intent") != "ADD_SELL":
        return {
            "success": False,
            "message": "I could not identify a product."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Product details are unclear. Please repeat."
        }
    try:
        database.add_sale(
            DB,
            items=data["items"],
            customer_id=data["customer_id"],
            customer_phone=data["customer_phone"],
            amount_paid=data["amount_paid"],
            payment_mode=data["payment_mode"],
            reference_note=data["reference_note"],
            original_transcript=data["original_transcript"],
            language=data["language"]
        )
        return {
            "success": True,
            "message": "Sale added succesfully."
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_cancel_sale(transcript):
    data = llm.parse_cancel_sale(transcript)
    if data.get("intent") != "CANCEL_SALE":
        return {
            "success": False,
            "message": "I could not identify a sale."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Sale details are unclear. Please repeat."
        }
    try:
        database.cancel_sale(
            DB,
            sale_id=data["sale_id"],
            refund_amount=data["refund_amount"],
            refund_mode=data["refund_mode"],
            refund_reference=data["refund_reference"],
            notes=data["notes"],
            original_transcript=data["original_transcript"],
            language=data["language"]
        )
        return {
            "success": True,
            "message": "Sale cancelled succesfully."
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_expense(transcript):
    data = llm.parse_expense(transcript)
    if data.get("intent") != "ADD_EXPENSE":
        return {
            "success": False,
            "message": "I could not identify expense."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Expense details are unclear. Please repeat."
        }
    try:
        database.add_expense(
            DB,
            category=data["category"],
            amount=data["amount"],
            payment_mode=data["payment_mode"],
            notes=data["notes"],
            original_transcript=data["original_transcript"],
            language=data["language"]
        )
        return {
            "success": True,
            "message": "Expense added succesfully."
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_purchase_history_by_name(transcript):
    data = llm.parse_purchase_history_by_name(transcript)
    if data.get("intent") != "GET_PRODUCT_PURCHASE_HISTORY":
        return {
            "success": False,
            "message": "I could not identify product."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Product details are unclear. Please repeat."
        }
    try:
        table = database.get_purchase_history_by_name(DB, data["name"])
        database.display(table)
        return {
            "success": True,
            "message": "Table identified.",
            "data": table
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def do_parse_customer_purchase_history(transcript):
    data = llm.parse_customer_purchase_history(transcript)
    if data.get("intent") != "GET_CUSTOMER_PURCHASE_HISTORY":
        return {
            "success": False,
            "message": "I could not identify customer."
        }
    if data.get("valid") is not True:
        return {
            "success": False,
            "message": "Customer details are unclear. Please repeat."
        }
    try:
        table = database.get_customer_purchase_history(DB, customer_id=data["customer_id"], customer_name=data["customer_name"])
        database.display(table)
        return {
            "success": True,
            "message": "Table identified.",
            "data": table
        }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def detect_action_intent(transcript):
    data = llm.detect_action_intent(transcript)
    try:
        if data in ("ADD_PURCHASE", "UPDATE_PRODUCT_PRICE", "ADJUST_STOCK", "ADD_SELL", "CANCEL_SALE", "ADD_EXPENSE"):
            return {
                "success": True,
                "message": "Action identified.",
                "state": data
            }
        else:
            return {
                "success": False,
                "message": "I could not identify an action."
            }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def detect_view_intent(transcript):
    data = llm.detect_view_intent(transcript)
    try:
        table = None
        state = None
        if data in ("GET_PRODUCT_PURCHASE_HISTORY", "GET_CUSTOMER_PURCHASE_HISTORY"):
            state = data
        elif data == "SHOW_ALL_PRODUCTS":
            table = database.get_all_products(DB)
            database.display(table)
        elif data == "SHOW_AVAILABLE_PRODUCTS":
            table = database.get_available_products(DB)
            database.display(table)
        elif data == "GET_PURCHASE_HISTORY":
            table = database.get_purchase_history(DB)
            database.display(table)
        elif data == "GET_STOCK_MOVEMENT":
            table = database.get_stock_movements(DB)
            database.display(table)
        elif data == "GET_STOCK_MOVEMENT_SUMMARY":
            table = database.get_stock_movement_summary(DB)
            database.display(table)
        elif data == "GET_ALL_CUSTOMERS":
            table = database.get_all_customers(DB)
            database.display(table)
        elif data == "GET_CUSTOMERS_WITH_UDHAAR":
            table = database.get_customers_with_udhaar(DB)
            database.display(table)
        elif data == "GET_EXPENSE_CATEGORY":
            table = database.get_expenses(DB)
            database.display(table)
        elif data == "GET_EXPENSE_SUMMARY":
            table = database.get_expense_summary(DB)
            database.displaytable()
        elif data == "GET_DAILY_METRICS":
            table = database.get_daily_metrics(DB)
            database.display_daily_metrics(table)
        elif data == "GET_CUSTOMERS_ABOVE_AMOUNT":
            table = database.get_customers_with_udhaar_above(DB)
            database.display(table)
        elif data == "PREDICT_RESTOCK":
            table = database.predict_restock(DB)
            database.display_restock(table)
        elif data == "GET_OLD_STOCK":
            table = database.get_old_stock(DB)
            database.display_old_stock(table)
        else:
            return {
                "success": False,
                "message": "I could not identify a view.",
            }
        if table is None:
            return {
                "success": True,
                "message": "View identified.",
                "state": state
            }
        else:
            return {
                "success": True,
                "message": "Table identified.",
                "data": table
            }
    except (KeyError, TypeError, ValueError) as e:
        return {
            "success": False,
            "message": str(e)
        }

def get_state():
    try:
        with open("state.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return []

def set_state(data):
    with open("state.json", "w") as file:
        return json.dump(data, file, indent=4)

def main(transcript, speak=True):
    database.init_db(DB)
    state = get_state()
    if len(state) != 0:
        if "DO" in state:
            if "ADD_PURCHASE" in state:
                response = do_add_purchase(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            elif "UPDATE_PRODUCT_PRICE" in state:
                response = do_parse_product_price(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            elif "ADJUST_STOCK" in state:
                response = do_parse_stock_adjustment(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            elif "ADD_SELL" in state:
                response = do_parse_sell(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            elif "CANCEL_SALE" in state:
                response = do_parse_cancel_sale(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            elif "ADD_EXPENSE" in state:
                response = do_parse_expense(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            else:
                response = detect_action_intent(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                if "state" in response:
                    state.append(response["state"])
                set_state(state)
                if not response["success"]:
                    set_state([])
                return response
        if "VIEW" in state:
            if "GET_PRODUCT_PURCHASE_HISTORY" in state:
                response = do_parse_purchase_history_by_name(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            if "GET_CUSTOMER_PURCHASE_HISTORY" in state:
                response = do_parse_customer_purchase_history(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                set_state([])
                return response
            else:
                response = detect_view_intent(transcript)
                print(f"\nAurora: {response["message"]}")
                voice.speak(response["message"])
                if "state" in response:
                    state.append(response["state"])
                    set_state(state)
                else:
                    set_state([])
                if not response["success"]:
                    set_state([])
                return response
    else:
        intent = llm.detect_menu_action(transcript)
        response = {}
        if intent == "HOME":
            state = []
            set_state(state)
            response["success"] = True
            response["message"] = "Home state identified."
            response["state"] = "HOME"
        elif intent == "DO":
            state = ["DO"]
            set_state(state)
            response["success"] = True
            response["message"] = "Action state identified."
            response["state"] = "DO"
        elif intent == "VIEW":
            state = ["VIEW"]
            set_state(state)
            response["success"] = True
            response["message"] = "View state identified."
            response["state"] = "VIEW"
        else:
            response = {
                "success": False,
                "message": "Sorry, I did not understand. Please say again.",
            }
        voice.speak(response["message"])
        return response

if __name__ == "__main__":
    try:
        print("Starting Aurora Infix...")
        print()
        print("[WISPR FLOW]")
        print("You can use Wispr Flow to speak instead of typing.")
        print("Activate Wispr Flow, speak your message, and wait for the text to appear.")
        print("Press ENTER when you're done.")
        print()
        voice.speak("Welcome to Aurora Infix.")
        while True: 
            main(input("You: "))
    except KeyboardInterrupt:
        print()
        print("Aurora stopped by user.")
        voice.speak("Aurora is shutting down. Goodbye!")
        print("Aurora Infix stopped.")