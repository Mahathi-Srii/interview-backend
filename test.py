from google import genai

client = genai.Client(api_key="AIzaSyBJjUgekloxgykzZfnBh3olG0IUz9kysqI")

for model in client.models.list():
    print(model.name)