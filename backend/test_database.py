"""
Database Testing Script
Run this to verify your database is set up correctly
"""

import mysql.connector
import db_helper

def test_database_connection():
    """Test if database connection works"""
    print("\n" + "="*60)
    print("TEST 1: Database Connection")
    print("="*60)
    try:
        # Test using db_helper's connection
        cnx = db_helper.cnx
        cursor = cnx.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        print("✓ Successfully connected to database!")
        return True
    except Exception as e:
        print(f"✗ Failed to connect to database: {e}")
        return False

def test_food_items():
    """Test if food items exist in database"""
    print("\n" + "="*60)
    print("TEST 2: Food Items in Database")
    print("="*60)
    try:
        # Use db_helper's connection instead
        cnx = db_helper.cnx
        cursor = cnx.cursor()
        cursor.execute("SELECT item_id, name, price FROM food_items")
        items = cursor.fetchall()
        
        if items:
            print("✓ Food items found:")
            for item in items:
                print(f"   ID: {item[0]}, Name: {item[1]}, Price: ${item[2]}")
            cursor.close()
            return True
        else:
            print("✗ No food items found in database")
            cursor.close()
            return False
    except Exception as e:
        print(f"✗ Error fetching food items: {e}")
        return False

def test_stored_procedure():
    """Test if stored procedure works"""
    print("\n" + "="*60)
    print("TEST 3: Stored Procedure (get_price_for_item)")
    print("="*60)
    try:
        # Use db_helper's connection instead
        cnx = db_helper.cnx
        cursor = cnx.cursor()
        
        # Test with existing item
        cursor.execute("SELECT get_price_for_item('Pizza')")
        price = cursor.fetchone()[0]
        
        if price and price > 0:
            print(f"✓ Pizza price: ${price}")
            cursor.close()
            return True
        else:
            print("✗ Could not get price for Pizza")
            cursor.close()
            return False
    except Exception as e:
        print(f"✗ Error testing stored procedure: {e}")
        return False

def test_insert_order():
    """Test inserting a complete order"""
    print("\n" + "="*60)
    print("TEST 4: Insert Test Order")
    print("="*60)
    try:
        # Get next order ID
        next_id = db_helper.get_next_order_id()
        print(f"   Next order ID: {next_id}")
        
        # Insert test order items
        print(f"   Inserting 2 Pizza...")
        result1 = db_helper.insert_order_item('Pizza', 2, next_id)
        
        print(f"   Inserting 1 Pasta Carbonara...")
        result2 = db_helper.insert_order_item('Pasta Carbonara', 1, next_id)
        
        if result1 == 1 and result2 == 1:
            print("✓ Test order items inserted successfully!")
            
            # Insert tracking
            db_helper.insert_order_tracking(next_id, "test order")
            print(f"✓ Order tracking added")
            
            # Get total
            total = db_helper.get_total_order_price(next_id)
            print(f"✓ Order total: ${total}")
            
            # Get status
            status = db_helper.get_order_status(next_id)
            print(f"✓ Order status: {status}")
            
            return True
        else:
            print("✗ Failed to insert test order")
            return False
    except Exception as e:
        print(f"✗ Error inserting test order: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_track_order():
    """Test tracking existing orders"""
    print("\n" + "="*60)
    print("TEST 5: Track Existing Orders")
    print("="*60)
    try:
        # Check order 40 (from your database dump)
        status = db_helper.get_order_status(40)
        if status:
            print(f"✓ Order 40 status: {status}")
            
            total = db_helper.get_total_order_price(40)
            print(f"✓ Order 40 total: ${total}")
            return True
        else:
            print("✗ Could not find order 40")
            return False
    except Exception as e:
        print(f"✗ Error tracking order: {e}")
        return False

def run_all_tests():
    """Run all database tests"""
    print("\n" + "="*60)
    print("RESTAURANT DATABASE TESTING SUITE")
    print("="*60)
    
    results = []
    
    # Run tests
    results.append(("Database Connection", test_database_connection()))
    results.append(("Food Items", test_food_items()))
    results.append(("Stored Procedure", test_stored_procedure()))
    results.append(("Insert Order", test_insert_order()))
    results.append(("Track Order", test_track_order()))
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{test_name:.<40} {status}")
    
    print("="*60)
    print(f"Total: {passed}/{total} tests passed")
    print("="*60)
    
    if passed == total:
        print("\n🎉 All tests passed! Your database is ready!")
        print("Next step: Start your FastAPI server and test with ngrok")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")

if __name__ == "__main__":
    run_all_tests()