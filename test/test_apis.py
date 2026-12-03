#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test script for GeoNetwork and Elasticsearch APIs."""

import sys
try:
    import requests
except ImportError:
    print("ERROR: requests library not installed")
    sys.exit(1)

def test_keyword_api():
    """Test GeoNetwork keyword search API."""
    print("\n" + "="*60)
    print("TEST 1: GeoNetwork Keywords API")
    print("="*60)
    
    url = "https://www.geocat.ch/geonetwork/srv/api/registries/vocabularies/search"
    params = {
        'q': 'water',
        'lang': 'fra',
        'rows': 100,
        'sort': 'DESC'
    }
    
    try:
        print(f"URL: {url}")
        print(f"Params: {params}")
        
        response = requests.get(url, params=params, timeout=5, verify=False)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"Response type: {type(data)}")
            print(f"Response keys: {data.keys() if isinstance(data, dict) else 'N/A (is list)'}")
            
            # Try to extract results
            if isinstance(data, dict):
                results = data.get('results', [])
            elif isinstance(data, list):
                results = data
            else:
                results = [data]
            
            print(f"Number of results: {len(results)}")
            if results:
                print(f"First result type: {type(results[0])}")
                print(f"First result: {results[0]}")
                
                # Try to extract value
                if isinstance(results[0], dict):
                    value = (results[0].get('value') or 
                            results[0].get('label') or 
                            results[0].get('name'))
                    print(f"Extracted value: {value}")
            
            print("✅ API RESPONDED SUCCESSFULLY")
            return True
        else:
            print(f"❌ API returned status {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def test_contact_api():
    """Test Elasticsearch contact search API."""
    print("\n" + "="*60)
    print("TEST 2: Elasticsearch Contact Search API")
    print("="*60)
    
    url = "https://www.geocat.ch/geonetwork/srv/api/search/records/_search"
    
    query_body = {
        "query": {
            "bool": {
                "must": [
                    {"query_string": {
                        "query": "*Federal*",
                        "fields": ["resourceTitleObject.*", "any"]
                    }}
                ],
                "filter": [
                    {"term": {"isTemplate": "s"}},
                    {"term": {"root": "cit:CI_Responsibility"}}
                ]
            }
        },
        "size": 20
    }
    
    try:
        print(f"URL: {url}")
        print(f"Query: {query_body}")
        
        response = requests.post(
            url,
            json=query_body,
            timeout=5,
            verify=False,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            hits = data.get('hits', {}).get('hits', [])
            print(f"Number of hits: {len(hits)}")
            
            if hits:
                print(f"First hit: {hits[0]}")
                source = hits[0].get('_source', {})
                print(f"First source keys: {source.keys() if source else 'None'}")
            
            print("✅ API RESPONDED SUCCESSFULLY")
            return True
        else:
            print(f"❌ API returned status {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("Testing GeoNetwork and Elasticsearch APIs...")
    
    kw_ok = test_keyword_api()
    contact_ok = test_contact_api()
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Keywords API: {'✅ OK' if kw_ok else '❌ FAILED'}")
    print(f"Contact API:  {'✅ OK' if contact_ok else '❌ FAILED'}")
    
    if kw_ok and contact_ok:
        print("\n✅ Both APIs are working!")
    else:
        print("\n❌ One or both APIs failed - check configuration")
        sys.exit(1)
