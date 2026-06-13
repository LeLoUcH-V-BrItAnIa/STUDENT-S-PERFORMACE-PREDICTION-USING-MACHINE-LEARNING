import google.generativeai as genai
import os

genai.configure(api_key='AIzaSyBPk7MRzSYz7TlhAa2H5kjsd0h6x3RuQHQ')

for model in genai.list_models():
    print(f"Name: {model.name}")
    print(f"Description: {model.description}")
    print(f"Supported Methods: {model.supported_generation_methods}\n")