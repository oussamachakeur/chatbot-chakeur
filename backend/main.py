# Author: Dhaval Patel. Codebasics YouTube Channel

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse
import db_helper
import generic_helper

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

inprogress_orders = {}

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "Backend is running!", "message": "POST to / for webhook"}

@app.post("/")
async def handle_request(request: Request):
    try:
        # Retrieve the JSON data from the request
        payload = await request.json()
        
        # Log the incoming request for debugging
        print("=" * 50)
        print("Received webhook request:")
        print(f"Intent: {payload['queryResult']['intent']['displayName']}")
        print(f"Parameters: {payload['queryResult']['parameters']}")
        print("=" * 50)

        # Extract the necessary information from the payload
        intent = payload['queryResult']['intent']['displayName']
        parameters = payload['queryResult']['parameters']
        output_contexts = payload['queryResult']['outputContexts']
        
        session_id = generic_helper.extract_session_id(output_contexts[0]["name"])
        print(f"Session ID: {session_id}")

        intent_handler_dict = {
            'new.order': handle_new_order,
            'order.add': add_to_order,
            'order.remove': remove_from_order,
            'order.complete': complete_order,
            'track.order': handle_track_order,
            'track.order.id': track_order,
            'Menu Intent': handle_menu,
            'Default Welcome Intent': handle_welcome
        }

        if intent not in intent_handler_dict:
            print(f"Warning: Intent '{intent}' not found in handler dict")
            return JSONResponse(content={
                "fulfillmentText": "Sorry, I couldn't understand that request."
            })

        return intent_handler_dict[intent](parameters, session_id)
    
    except Exception as e:
        print(f"Error in handle_request: {str(e)}")
        import traceback
        traceback.print_exc()
        return JSONResponse(content={
            "fulfillmentText": "Sorry, there was an error processing your request."
        })

def handle_new_order(parameters: dict, session_id: str):
    """Optional handler for new.order intent"""
    print(f"Starting new order for session: {session_id}")
    # Clear any existing order for this session
    if session_id in inprogress_orders:
        del inprogress_orders[session_id]
    
    return JSONResponse(content={
        "fulfillmentText": "Great! What would you like to order? For example, you can say '2 pizzas and 1 pasta'"
    })

def handle_track_order(parameters: dict, session_id: str):
    """Optional handler for track.order intent"""
    print(f"User wants to track order, session: {session_id}")
    return JSONResponse(content={
        "fulfillmentText": "Sure! Please provide your order ID number."
    })

def handle_menu(parameters: dict, session_id: str):
    """Handler for Menu Intent"""
    print(f"User requested menu, session: {session_id}")
    return JSONResponse(content={
        "fulfillmentText": "Here's our menu:\n🥗 Caesar Salad - $6\n🍝 Pasta Carbonara - $7\n🍕 Pizza - $8\n\nWould you like to place an order?"
    })

def handle_welcome(parameters: dict, session_id: str):
    """Handler for Default Welcome Intent"""
    print(f"User greeted, session: {session_id}")
    return JSONResponse(content={
        "fulfillmentText": "Welcome to our restaurant! 🍕 You can say 'show menu' to see our items or 'I want to order' to place an order."
    })

def save_to_db(order: dict):
    next_order_id = db_helper.get_next_order_id()
    print(f"Saving order with ID: {next_order_id}")
    print(f"Order contents: {order}")

    # Insert individual items along with quantity in orders table
    for food_item, quantity in order.items():
        rcode = db_helper.insert_order_item(
            food_item,
            quantity,
            next_order_id
        )

        if rcode == -1:
            print(f"Failed to insert item: {food_item}")
            return -1
        else:
            print(f"Successfully inserted: {quantity} x {food_item}")

    # Now insert order tracking status
    db_helper.insert_order_tracking(next_order_id, "in progress")
    print(f"Order tracking added with status: in progress")

    return next_order_id

def complete_order(parameters: dict, session_id: str):
    print(f"Completing order for session: {session_id}")
    
    if session_id not in inprogress_orders:
        fulfillment_text = "I'm having a trouble finding your order. Sorry! Can you place a new order please?"
        print("No order found in session")
    else:
        order = inprogress_orders[session_id]
        print(f"Found order in session: {order}")
        
        order_id = save_to_db(order)
        if order_id == -1:
            fulfillment_text = "Sorry, I couldn't process your order due to a backend error. " \
                               "Please place a new order again"
            print("Database error while saving order")
        else:
            order_total = db_helper.get_total_order_price(order_id)
            print(f"Order saved successfully! Order ID: {order_id}, Total: {order_total}")

            fulfillment_text = f"Awesome. We have placed your order. " \
                           f"Here is your order id # {order_id}. " \
                           f"Your order total is ${order_total} which you can pay at the time of delivery!"

        del inprogress_orders[session_id]
        print(f"Cleared session order")

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


def add_to_order(parameters: dict, session_id: str):
    print(f"Adding to order for session: {session_id}")
    print(f"Parameters: {parameters}")
    
    # Support both parameter names from Dialogflow
    food_items = parameters.get("food-item") or parameters.get("dish_name")
    quantities = parameters.get("number") or parameters.get("quantity")
    
    # Convert to lists if they aren't already
    if not isinstance(food_items, list):
        food_items = [food_items] if food_items else []
    if not isinstance(quantities, list):
        quantities = [quantities] if quantities else []

    if len(food_items) != len(quantities):
        fulfillment_text = "Sorry I didn't understand. Can you please specify food items and quantities clearly?"
        print("Mismatch between food items and quantities")
    else:
        new_food_dict = dict(zip(food_items, quantities))
        print(f"New items to add: {new_food_dict}")

        if session_id in inprogress_orders:
            current_food_dict = inprogress_orders[session_id]
            current_food_dict.update(new_food_dict)
            inprogress_orders[session_id] = current_food_dict
            print(f"Updated existing order")
        else:
            inprogress_orders[session_id] = new_food_dict
            print(f"Created new order")

        print(f"Current order state: {inprogress_orders[session_id]}")
        order_str = generic_helper.get_str_from_food_dict(inprogress_orders[session_id])
        fulfillment_text = f"So far you have: {order_str}. Do you need anything else?"

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


def remove_from_order(parameters: dict, session_id: str):
    print(f"Removing from order for session: {session_id}")
    
    if session_id not in inprogress_orders:
        print("No order found in session")
        return JSONResponse(content={
            "fulfillmentText": "I'm having a trouble finding your order. Sorry! Can you place a new order please?"
        })
    
    # Support both parameter names
    food_items = parameters.get("food-item") or parameters.get("dish_name")
    
    # Convert to list if not already
    if not isinstance(food_items, list):
        food_items = [food_items] if food_items else []
    
    current_order = inprogress_orders[session_id]
    print(f"Current order: {current_order}")
    print(f"Items to remove: {food_items}")

    removed_items = []
    no_such_items = []

    for item in food_items:
        if item not in current_order:
            no_such_items.append(item)
        else:
            removed_items.append(item)
            del current_order[item]

    print(f"Removed items: {removed_items}")
    print(f"Items not found: {no_such_items}")

    if len(removed_items) > 0:
        fulfillment_text = f'Removed {",".join(removed_items)} from your order!'

    if len(no_such_items) > 0:
        fulfillment_text = f' Your current order does not have {",".join(no_such_items)}'

    if len(current_order.keys()) == 0:
        fulfillment_text += " Your order is empty!"
    else:
        order_str = generic_helper.get_str_from_food_dict(current_order)
        fulfillment_text += f" Here is what is left in your order: {order_str}"

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


def track_order(parameters: dict, session_id: str):
    print(f"Tracking order for session: {session_id}")
    print(f"Parameters: {parameters}")
    
    order_id = int(parameters['order_id'])
    print(f"Looking up order ID: {order_id}")
    
    order_status = db_helper.get_order_status(order_id)
    
    if order_status:
        fulfillment_text = f"The order status for order id: {order_id} is: {order_status}"
        print(f"Found order status: {order_status}")
    else:
        fulfillment_text = f"No order found with order id: {order_id}"
        print(f"Order not found")

    return JSONResponse(content={
        "fulfillmentText": fulfillment_text
    })


if __name__ == "__main__":
    import uvicorn
    print("Starting FastAPI server...")
    print("Server will run on http://localhost:8000")
    print("Use ngrok to expose this to the internet")
    uvicorn.run(app, host="0.0.0.0", port=8000)