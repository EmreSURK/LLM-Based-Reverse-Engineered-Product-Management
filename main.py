# run these commands first.
# pip install google-generativeai
# export GEMINI_API_KEY="your_api_key_here"

import os
import google.generativeai as genai

# Configure your API key
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

# Configuration for noise filtering
TARGET_DIR = "." # Change this to your project directory
IGNORE_DIRS = {'.git', 'node_modules', 'venv', '__pycache__', 'build', 'dist'}
IGNORE_EXTS = {'.jpg', '.png', '.gif', '.zip', '.pdf', '.lock', '.exe', '.mp4'}

SYSTEM_PROMPT = """You are an AI-Powered Product Management Assistant. 
Analyze the user's request against the provided codebase context.
1. If the request is ambiguous or missing technical constraints (like DB fields, security, scopes), respond ONLY with 'CLARIFICATION_REQUIRED:' followed by numbered questions referencing specific files/lines.
2. If the request is clear (or questions are answered), respond ONLY with 'TICKET:' followed by a complete Jira Ticket in Markdown. Include: Title, Description, Affected Files (Code Pointers), Edge Cases, Domino Effect Analysis, Acceptance Criteria, Technical Notes (SQL schema/Hooks), and Estimated Effort.
Do not wrap your initial response in markdown blocks, start directly with the keywords."""

def process_codebase(directory):
    code_context = ""
    processed, skipped = 0, 0
    orig_size, opt_size = 0, 0

    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file in files:
            filepath = os.path.join(root, file)
            orig_size += os.path.getsize(filepath)
            
            if any(file.endswith(ext) for ext in IGNORE_EXTS):
                skipped += 1
                continue
            
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # Noise filtering: remove empty lines to save tokens
                    minified = "\n".join([line for line in content.splitlines() if line.strip()])
                    code_context += f"\n--- File: {filepath} ---\n{minified}\n"
                    opt_size += len(minified.encode('utf-8'))
                    processed += 1
            except Exception:
                skipped += 1 # Skip unreadable/binary files
                
    return code_context, processed, skipped, orig_size, opt_size

def main():
    print("============================================================")
    print(" AI-POWERED PRODUCT MANAGEMENT ASSISTANT ")
    print("  Jira Ticket Enrichment Tool ")
    print("============================================================")
    print(" STEP 1: Preparing Code Base ")
    print("---------------------------------------- ")
    
    code_context, processed, skipped, orig_size, opt_size = process_codebase(TARGET_DIR)
    
    orig_mb = orig_size / (1024 * 1024)
    opt_mb = opt_size / (1024 * 1024)
    savings = 0 if orig_size == 0 else ((orig_size - opt_size) / orig_size) * 100
    est_tokens = opt_size // 4 # General rule: 4 chars = 1 token
    
    print(f"  ✓ {processed} files processed ({skipped} skipped) ")
    print(f"  ✓ Size: {orig_mb:.1f}MB → {opt_mb:.1f}MB (-{savings:.0f}%) ")
    print(f"  ✓ Estimated tokens: {est_tokens:,} ")
    
    print(" STEP 2: Preparing Cache ")
    print("---------------------------------------- ")
    # Using Gemini 1.5 Pro to handle the large context.
    model = genai.GenerativeModel('gemini-1.5-pro', system_instruction=SYSTEM_PROMPT)
    chat = model.start_chat(history=[])
    
    # We send the codebase silently in the first message to simulate caching the context
    initial_context = f"Here is the codebase context:\n{code_context}\n\nPlease wait for the user request."
    chat.send_message(initial_context)
    print(" Using existing context memory for processing ")
    
    print("============================================================")
    print(" ENTER PM REQUEST ")
    print("============================================================")
    print("Hint: Type your feature request or change order.")
    print("Type 'q' to exit.")
    print("------------------------------------------------------------")
    
    user_request = input("Your Request:\n> ")
    if user_request.lower() == 'q': return
    
    print("============================================================")
    print(" REQUEST ANALYSIS STARTING ")
    print("============================================================")
    
    round_num = 1
    prompt = user_request
    
    while True:
        print(f" Round {round_num}: Checking for ambiguity... ")
        print("---------------------------------------- ")
        
        response = chat.send_message(prompt).text.strip()
        
        if response.startswith("CLARIFICATION_REQUIRED:"):
            print(" CLARIFICATION REQUIRED: ")
            print("---------------------------------------- ")
            print(response.replace("CLARIFICATION_REQUIRED:", "").strip())
            print("---------------------------------------- ")
            print("Please answer the questions above:")
            print("(You can answer all questions at once)")
            print("---------------------------------------- ")
            
            user_answers = input("Your Answers:\n> ")
            if user_answers.lower() == 'q': return
            
            prompt = f"User answers: {user_answers}. Now generate the ticket or ask further questions."
            round_num += 1
            
        elif response.startswith("TICKET:"):
            print(" Request is sufficiently clear, generating Jira ticket... ")
            print("============================================================")
            print(" GENERATING JIRA TICKET... ")
            print("============================================================")
            
            ticket_content = response.replace("TICKET:", "").strip()
            print(ticket_content)
            
            # Save to file
            with open("generated_ticket.md", "w", encoding="utf-8") as f:
                f.write(ticket_content)
                
            print("\n============================================================ SUMMARY")
            print(f"Clarification rounds: {round_num}")
            print("Ticket saved: ./generated_ticket.md")
            break
        else:
            # Fallback if the model didn't strictly follow the keyword instructions
            print(response)
            prompt = input("Your Reply:\n> ")

if __name__ == "__main__":
    main()
