import requests

# حط التوكن تبعك الحقيقي هون بدل النجوم
API_TOKEN = "syriana-977e61f2d63e8620ad56cc6ec2c2dbdabd185e882ea1a6d5540c8ad0db00e33e" 
URL = "https://api.market-almlk.com/client/api/products"

headers = {
    "api-token": API_TOKEN
}

# رسالة بالانجليزي مشان الـ CMD ما يطلع رموز غريبة
print("Fetching data from API... Please wait.")

try:
    response = requests.get(URL, headers=headers)
    products = response.json()
    
    # إنشاء ملف نصي وفتحه بصيغة تدعم اللغة العربية (utf-8)
    with open("services_list.txt", "w", encoding="utf-8") as file:
        file.write("=== قائمة الخدمات المتاحة من الموقع ===\n\n")
        
        for p in products:
            product_id = p.get('id', 'N/A')
            name = p.get('name', 'N/A')
            price = p.get('price', 'N/A')
            category = p.get('category_name', 'N/A')
            
            # تجهيز السطر اللي رح ينكتب بالملف
            line = f"📦 القسم: {category} | 🆔 الآيدي: {product_id} | 🎮 الاسم: {name} | 💰 السعر عندهم: {price}$\n"
            file.write(line)
            file.write("-" * 70 + "\n")
            
    print("Success! Data saved to 'services_list.txt'")
    print("تم حفظ البيانات بنجاح في ملف services_list.txt بجانب هذا السكريبت.")
        
except Exception as e:
    print(f"Error occurred: {e}")