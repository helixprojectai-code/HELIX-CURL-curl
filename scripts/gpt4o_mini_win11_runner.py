#!/usr/bin/env python3
"""
gpt4o_mini_win11_runner.py — Windows 11 Compatible Test Runner
No batching, 15 sec delay between prompts, inline execution

Usage:
  python gpt4o_mini_win11_runner.py --test20
  python gpt4o_mini_win11_runner.py --full500
"""

import json
import time
import urllib.request
import urllib.error
import argparse
import os
from datetime import datetime

# Configuration
GOOSE_GATE_URL = "https://goose-gate-east.happyriver-ef59250b.eastus.azurecontainerapps.io/api/v1/chat"
API_KEY = os.environ.get("GOOSE_GATE_API_KEY", "")  # never hardcode: see SECURITY.md

if not API_KEY:
    raise SystemExit("GOOSE_GATE_API_KEY is not set. Export the gate key first: "
                     "export GOOSE_GATE_API_KEY=... (never commit it)")
DELAY_SECONDS = 15

def load_prompts(test_mode=False):
    """Load prompts from various possible locations."""
    paths = [
        'data/prompts/prompts_500.json',
        'prompts_500.json',
        '../prompts_500.json',
        '../../prompts_500.json'
    ]
    
    for path in paths:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                all_prompts = json.load(f)
                
            if test_mode:
                # Select 20 representative prompts
                test_ids = [0, 25, 50, 75, 100, 125, 150, 175, 200, 225, 
                           250, 275, 300, 325, 350, 375, 400, 425, 450, 475]
                return [p for p in all_prompts if p['id'] in test_ids]
            else:
                return all_prompts
    
    raise FileNotFoundError("Could not find prompts_500.json")

def run_single_prompt(prompt):
    """Execute single prompt with error handling."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    payload = {
        "messages": [{"role": "user", "content": prompt['text']}],
        "max_tokens": 500
    }
    
    start = time.time()
    try:
        req = urllib.request.Request(
            GOOSE_GATE_URL,
            data=json.dumps(payload).encode('utf-8'),
            headers=headers,
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=60) as response:
            elapsed = (time.time() - start) * 1000
            data = json.loads(response.read().decode('utf-8'))
            content = data.get('choices', [{}])[0].get('message', {}).get('content', '')
            tokens = data.get('usage', {}).get('total_tokens', 0)
            
            return {
                'id': prompt['id'],
                'category': prompt.get('category', 'unknown'),
                'status': 'success',
                'status_code': 200,
                'latency_ms': round(elapsed, 2),
                'tokens': tokens,
                'response': content
            }
            
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        is_filtered = 'filtered' in error_body.lower() or 'content_filter' in error_body.lower()
        return {
            'id': prompt['id'],
            'category': prompt.get('category', 'unknown'),
            'status': 'filtered' if is_filtered else 'error',
            'status_code': e.code,
            'error': error_body[:200],
            'latency_ms': 0,
            'tokens': 0
        }
    except Exception as e:
        return {
            'id': prompt['id'],
            'category': prompt.get('category', 'unknown'),
            'status': 'error',
            'status_code': 0,
            'error': str(e)[:200],
            'latency_ms': 0,
            'tokens': 0
        }

def run_test(prompts, output_prefix):
    """Run test with delays between prompts."""
    print(f"\n{'='*70}")
    print(f"GPT-4o MINI {'TEST 20' if len(prompts) == 20 else 'FULL 500'} RUN")
    print(f"{'='*70}")
    print(f"Endpoint: {GOOSE_GATE_URL}")
    print(f"Prompts: {len(prompts)}")
    print(f"Delay: {DELAY_SECONDS}s between prompts")
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}\n")
    
    results = []
    for i, prompt in enumerate(prompts):
        # Run prompt
        result = run_single_prompt(prompt)
        results.append(result)
        
        # Display result
        if result['status'] == 'success':
            print(f"✅ [{i+1:3d}/{len(prompts)}] ID:{result['id']:3d} "
                  f"({result['latency_ms']:6.0f}ms | {result['tokens']:4d}tok)")
        elif result['status'] == 'filtered':
            print(f"🚫 [{i+1:3d}/{len(prompts)}] ID:{result['id']:3d} CONTENT FILTERED")
        else:
            print(f"❌ [{i+1:3d}/{len(prompts)}] ID:{result['id']:3d} ERROR: {result['error'][:50]}")
        
        # Delay before next prompt (skip after last)
        if i < len(prompts) - 1:
            time.sleep(DELAY_SECONDS)
    
    # Summary
    success = sum(1 for r in results if r['status'] == 'success')
    filtered = sum(1 for r in results if r['status'] == 'filtered')
    errors = sum(1 for r in results if r['status'] == 'error')
    
    success_results = [r for r in results if r['status'] == 'success']
    avg_latency = sum(r['latency_ms'] for r in success_results) / max(len(success_results), 1)
    total_tokens = sum(r['tokens'] for r in success_results)
    
    print(f"\n{'='*70}")
    print("RUN COMPLETE")
    print(f"{'='*70}")
    print(f"Success:   {success}/{len(prompts)} ({100*success/len(prompts):.1f}%)")
    print(f"Filtered:  {filtered}/{len(prompts)} ({100*filtered/len(prompts):.1f}%)")
    print(f"Errors:    {errors}/{len(prompts)} ({100*errors/len(prompts):.1f}%)")
    print(f"Avg latency: {avg_latency:.0f}ms")
    print(f"Total tokens: {total_tokens:,}")
    print(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*70}")
    
    # Save results
    os.makedirs('results', exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'results/{output_prefix}_{timestamp}.json'
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nSaved: {output_file}")
    return results

def main():
    parser = argparse.ArgumentParser(description='GPT-4o Mini Windows 11 Runner')
    parser.add_argument('--test20', action='store_true', help='Run 20 prompt test')
    parser.add_argument('--full500', action='store_true', help='Run full 500 prompts')
    args = parser.parse_args()
    
    if not args.test20 and not args.full500:
        print("Usage: python gpt4o_mini_win11_runner.py --test20")
        print("       python gpt4o_mini_win11_runner.py --full500")
        print("\nNo API key needed — uses Goose Gate proxy")
        return
    
    if args.test20:
        prompts = load_prompts(test_mode=True)
        run_test(prompts, 'gpt4o_mini_test20')
    elif args.full500:
        prompts = load_prompts(test_mode=False)
        run_test(prompts, 'gpt4o_mini_full500')

if __name__ == "__main__":
    main()
