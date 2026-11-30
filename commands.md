
# Aurora – Voice Command Reference

## 1. HOME – Navigation

Used when the user wants to return to the home screen or main menu.

### English
- Go home
- Back to home
- Open home screen
- Return to main menu
- Take me to home
- Show dashboard

### Hindi
- होम पर जाओ
- वापस होम पर चलो
- मुख्य मेनू खोलो
- होम स्क्रीन दिखाओ
- डैशबोर्ड खोलो

### Hinglish
- Home pe jao
- Wapas home chalo
- Main menu kholo
- Dashboard dikhao

## 2. VIEW – Display and Retrieve Information

Used when the user wants to see, check, search or retrieve existing information.

### 2.1 SHOW_ALL_PRODUCTS
- Show all products
- List all products
- Show product list
- सभी प्रोडक्ट दिखाओ
- Saare products dikhao

### 2.2 SHOW_AVAILABLE_PRODUCTS
- Show available products
- Show products in stock
- Which products are available?
- उपलब्ध प्रोडक्ट दिखाओ
- Kaun se products stock mein hain?

### 2.3 GET_PURCHASE_HISTORY
- Show purchase history
- Show all purchases
- What did I purchase?
- खरीदारी का इतिहास दिखाओ
- Saari purchases dikhao

### 2.4 GET_PRODUCT_PURCHASE_HISTORY
- Show rice purchase history
- How much rice did I purchase?
- Show oil buying history
- चावल की खरीदारी दिखाओ
- Chawal ki purchase history dikhao

### 2.5 GET_STOCK_MOVEMENT
- Show stock movement
- Show stock in and out history
- Show damaged stock records
- स्टॉक में हुए बदलाव दिखाओ
- Stock movement history dikhao

### 2.6 GET_STOCK_MOVEMENT_SUMMARY
- Show stock movement summary
- Give me stock movement report
- Show total stock adjustments
- स्टॉक बदलाव का सारांश दिखाओ
- Stock adjustment summary dikhao

### 2.7 GET_SALE_DETAILS
- Show sale 123 details
- Get sale information for 123
- What was sold in sale 123?
- सेल नंबर 123 की जानकारी दिखाओ
- Sale 123 ki details dikhao

### 2.8 GET_ALL_CUSTOMERS
- Show all customers
- List all customers
- Customer list
- सभी ग्राहक दिखाओ
- Saare customers dikhao

### 2.9 GET_CUSTOMERS_WITH_UDHAAR
- Show customers with udhaar
- Who owes me money?
- Show pending credit customers
- उधार वाले ग्राहक दिखाओ
- Udhaar wale customers dikhao

### 2.10 GET_CUSTOMER_PURCHASE_HISTORY
- Show Rahul's purchase history
- What did Rahul buy?
- Show customer purchase records
- राहुल की खरीदारी का इतिहास दिखाओ
- Rahul ki purchase history dikhao

### 2.11 GET_EXPENSE_CATEGORY
- Show expense categories
- Show electricity and rent expenses
- Which categories have expenses?
- खर्च की कैटेगरी दिखाओ
- Expense categories dikhao

### 2.12 GET_EXPENSE_SUMMARY
- Show expense summary
- How much did I spend?
- Show monthly expenses
- कुल खर्च दिखाओ
- Expense summary dikhao

### 2.13 GET_DAILY_METRICS
- Show today's business metrics
- Show daily sales and profit
- How was today's business?
- आज का बिजनेस दिखाओ
- Aaj ka business report dikhao

### 2.14 GET_CUSTOMERS_ABOVE_AMOUNT
- Show customers owing more than 5000 rupees
- Customers above 10000 udhaar
- Show high credit customers
- 5000 रुपये से ज्यादा उधार वाले ग्राहक दिखाओ
- 5000 se jyada udhaar wale customers dikhao

### 2.15 PREDICT_RESTOCK
- Predict restocking requirements
- Which products need restocking?
- Which products are running low?
- कौन से प्रोडक्ट दोबारा मंगाने हैं?
- Kaun se products restock karne hain?

### 2.16 GET_OLD_STOCK
- Show old stock
- Find products lying in stock for a long time
- Show unsold old inventory
- पुराना स्टॉक दिखाओ
- Purana stock dikhao

## 3. DO – Perform Business Operations

Used when the user wants to create, update, cancel or modify business records.

### 3.1 ADD_PURCHASE
- Add purchase
- I bought 10 kg rice at 40 rupees per kg
- Record new stock purchase
- खरीदारी जोड़ो
- 10 किलो चावल 40 रुपये किलो खरीदा

### 3.2 UPDATE_PRODUCT_PRICE
- Update rice selling price to 60 rupees per kg
- Change product price
- Set new selling price
- चावल का बिक्री भाव 60 रुपये किलो कर दो
- Rice ka selling price update karo

### 3.3 ADJUST_STOCK

#### DAMAGE
- 5 kg rice got damaged
- Record 10 damaged biscuit packets
- 5 किलो चावल खराब हो गया
- 5 kilo chawal damage ho gaya

#### STOCK_ADJUSTMENT
- Increase rice stock by 10 kg
- Reduce rice stock by 5 kg
- चावल का स्टॉक 5 किलो कम कर दो
- Chawal ka stock 5 kilo badha do

### 3.4 ADD_SELL
- Sell 2 kg rice at 80 rupees per kg
- Sold 5 packets of biscuits
- Record a new sale
- 2 किलो चावल बेच दो
- 2 kilo chawal 80 rupaye kilo bech do

### 3.5 CANCEL_SALE
- Cancel sale 123
- Cancel sale 123 and refund 500 rupees in cash
- रसीद नंबर 123 रद्द करो
- Sale 123 cancel karo aur 500 rupaye refund karo

### 3.6 ADD_EXPENSE
- Add 500 rupees electricity expense
- Record shop rent of 5000 rupees
- Add transportation expense
- बिजली का खर्च 500 रुपये जोड़ो
- Dukaan ka kiraya 5000 rupaye add karo

## 4. CONFIRMATION – Transaction Confirmation

Used when Aurora asks the user to confirm an operation.

### YES
- Yes
- Confirm
- Okay, do it
- Go ahead
- हाँ
- कर दो
- Haan kar do

### NO
- No
- Cancel
- Don't do it
- नहीं
- मत करो
- Nahi, cancel karo

### UNCLEAR
- Maybe
- Wait
- Let me think
- Is this correct?
- पता नहीं
- एक मिनट रुको

## 5. INTENT CLASSIFICATION RULES

| User intention | Expected action |
|---|---|
| Navigate to home screen | HOME |
| Display information | VIEW |
| Perform a business operation | DO |
| Confirm an operation | YES |
| Reject an operation | NO |
| Unclear or unrelated speech | OTHER / UNCLEAR |

### Important Rules

1. Do not confuse viewing an existing record with creating a new record.
2. "Show purchase history" means VIEW.
3. "Add a purchase" means DO.
4. "Show available products" means VIEW.
5. "Update product price" means DO.
6. "Show damaged stock" means VIEW.
7. "Record damaged stock" means DO.
8. Never execute a business operation without the required confirmation.
9. Do not invent product IDs, batch IDs, customer IDs or sale IDs.
10. Support multilingual and mixed-language commands.
11. If the user's intention is unclear, return OTHER.
12. Confirmation must be handled separately from intent classification.

## 6. SUPPORTED LANGUAGES

Aurora should understand:

1. English
2. Hindi
3. Hinglish
4. Bengali
5. Marathi
6. Tamil
7. Telugu
8. Kannada
9. Malayalam
10. Gujarati
11. Punjabi
12. Odia
13. Assamese

Commands may be spoken in native scripts, Roman scripts or mixed-language speech.