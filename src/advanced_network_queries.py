# ADVANCED NETWORK ANALYSIS QUERIES
# Bu kodları çalıştırarak daha derin analizler yapabilirsiniz

import pickle
import networkx as nx
import pandas as pd
from collections import Counter, defaultdict

def load_graph():
    """Graph'ı yükle"""
    with open("twitter_7day_mega_graph.pkl", 'rb') as f:
        return pickle.load(f)

# =================
# QUESTION 1: Kim bu 7 süper kullanıcı?
# =================
def identify_super_users():
    """7 süper kullanıcıyı tanımla"""
    graph = load_graph()
    
    print("👥 THE MAGNIFICENT 7 - SUPER USERS")
    print("=" * 40)
    
    for node, attrs in graph.nodes(data=True):
        if attrs.get('node_type') == 'USER':
            screen_name = attrs.get('user_screen_name', 'Unknown')
            user_name = attrs.get('user_name', 'Unknown')
            tweets = attrs.get('daily_tweet_count', 0)
            influence = attrs.get('daily_influence_score', 0)
            
            print(f"🤖 @{screen_name}")
            print(f"   📝 Name: {user_name}")
            print(f"   📊 Daily Tweets: {tweets:,}")
            print(f"   💪 Influence: {influence:,}")
            print()

# =================
# QUESTION 2: Top hashtag'ler neler?
# =================
def analyze_top_hashtags(top_n=25):
    """En popüler hashtag'leri analiz et"""
    graph = load_graph()
    
    print(f"🏷️ TOP {top_n} HASHTAGS")
    print("=" * 30)
    
    hashtags = []
    for node, attrs in graph.nodes(data=True):
        if attrs.get('node_type') == 'HASHTAG':
            text = attrs.get('hashtag_text', '')
            usage = attrs.get('usage_count', 0)
            users = attrs.get('unique_users', 0)
            hashtags.append((text, usage, users))
    
    # Sort by usage
    hashtags.sort(key=lambda x: x[1], reverse=True)
    
    for i, (tag, usage, users) in enumerate(hashtags[:top_n], 1):
        print(f"{i:2d}. #{tag}")
        print(f"    📊 Uses: {usage:,}, 👥 Users: {users:,}")

# =================
# QUESTION 3: Hashtag co-occurrence network'ü
# =================
def analyze_hashtag_cooccurrence():
    """Hashtag co-occurrence network'ünü analiz et"""
    graph = load_graph()
    
    print("🤝 HASHTAG CO-OCCURRENCE ANALYSIS")
    print("=" * 35)
    
    cooccurrences = []
    for u, v, attrs in graph.edges(data=True):
        if attrs.get('relationship_type') == 'CO_OCCURS':
            weight = attrs.get('weight', 0)
            tag1 = graph.nodes[u].get('hashtag_text', '')
            tag2 = graph.nodes[v].get('hashtag_text', '')
            cooccurrences.append((tag1, tag2, weight))
    
    # Sort by strength
    cooccurrences.sort(key=lambda x: x[2], reverse=True)
    
    print(f"🔗 STRONGEST HASHTAG PAIRS:")
    for i, (tag1, tag2, weight) in enumerate(cooccurrences[:20], 1):
        print(f"{i:2d}. #{tag1} ↔ #{tag2}: {weight:,} co-occurrences")

# =================
# QUESTION 4: Temporal analysis - hangi saatlerde peak activity?
# =================
def analyze_temporal_patterns():
    """Zaman bazlı aktivite desenleri"""
    graph = load_graph()
    
    print("⏰ TEMPORAL ACTIVITY PATTERNS")
    print("=" * 30)
    
    hourly_activity = Counter()
    daily_activity = Counter()
    
    for node, attrs in graph.nodes(data=True):
        if attrs.get('node_type') == 'TWEET':
            hour = attrs.get('hour')
            day = attrs.get('day')
            
            if hour is not None:
                hourly_activity[hour] += 1
            if day:
                daily_activity[day] += 1
    
    print("🕐 HOURLY PEAKS:")
    for hour, count in hourly_activity.most_common(10):
        print(f"  {hour:02d}:00 - {count:,} tweets")
    
    print("\n📅 DAILY ACTIVITY:")
    for day, count in sorted(daily_activity.items()):
        print(f"  {day}: {count:,} tweets")

# =================
# QUESTION 5: Network centrality - en influential node'lar
# =================
def analyze_network_centrality():
    """Network centrality analizi"""
    graph = load_graph()
    
    print("🌟 NETWORK CENTRALITY ANALYSIS")
    print("=" * 32)
    
    # Degree centrality
    degree_centrality = nx.degree_centrality(graph)
    
    # Top central nodes
    central_nodes = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:15]
    
    print("👑 MOST CENTRAL NODES:")
    for i, (node, centrality) in enumerate(central_nodes, 1):
        node_type = graph.nodes[node].get('node_type', 'unknown')
        
        if node_type == 'HASHTAG':
            text = graph.nodes[node].get('hashtag_text', 'unknown')
            print(f"{i:2d}. #{text} (Hashtag) - Centrality: {centrality:.4f}")
        elif node_type == 'USER':
            screen_name = graph.nodes[node].get('user_screen_name', 'unknown')
            print(f"{i:2d}. @{screen_name} (User) - Centrality: {centrality:.4f}")
        else:
            print(f"{i:2d}. {node} ({node_type}) - Centrality: {centrality:.4f}")

# =================
# QUESTION 6: Semantic clusters - hashtag communities
# =================
def find_hashtag_communities():
    """Hashtag community'lerini bul"""
    graph = load_graph()
    
    print("🏘️ HASHTAG COMMUNITIES")
    print("=" * 22)
    
    # Create hashtag-only subgraph
    hashtag_nodes = [node for node, attrs in graph.nodes(data=True) 
                     if attrs.get('node_type') == 'HASHTAG']
    
    hashtag_subgraph = graph.subgraph(hashtag_nodes)
    
    print(f"🏷️ Hashtag subgraph: {hashtag_subgraph.number_of_nodes():,} nodes")
    print(f"🔗 Co-occurrence edges: {hashtag_subgraph.number_of_edges():,} edges")
    
    # Find connected components (communities)
    if hashtag_subgraph.number_of_edges() > 0:
        communities = list(nx.connected_components(hashtag_subgraph.to_undirected()))
        
        print(f"\n🏘️ Found {len(communities)} hashtag communities:")
        
        # Sort by size
        communities.sort(key=len, reverse=True)
        
        for i, community in enumerate(communities[:5], 1):
            if len(community) >= 3:  # Only show communities with 3+ hashtags
                print(f"\n  Community {i} ({len(community)} hashtags):")
                hashtag_texts = []
                for node in community:
                    text = graph.nodes[node].get('hashtag_text', 'unknown')
                    hashtag_texts.append(text)
                
                # Show first few hashtags
                sample_tags = hashtag_texts[:8]  # First 8 hashtags
                print(f"    {', '.join(f'#{tag}' for tag in sample_tags)}")
                if len(hashtag_texts) > 8:
                    print(f"    ... and {len(hashtag_texts) - 8} more")

# =================
# MASTER QUERY RUNNER
# =================
def run_all_advanced_queries():
    """Tüm advanced query'leri çalıştır"""
    print("🚀 ADVANCED TWITTER NETWORK ANALYSIS")
    print("=" * 80)
    
    print("\n" + "🔍" * 60)
    identify_super_users()
    
    print("\n" + "🏷️" * 60) 
    analyze_top_hashtags(25)
    
    print("\n" + "🤝" * 60)
    analyze_hashtag_cooccurrence()
    
    print("\n" + "⏰" * 60)
    analyze_temporal_patterns()
    
    print("\n" + "🌟" * 60)
    analyze_network_centrality()
    
    print("\n" + "🏘️" * 60)
    find_hashtag_communities()
    
    print("\n" + "✅" * 60)
    print("🎉 ALL ADVANCED ANALYSES COMPLETED!")
    print("💎 This network reveals fascinating coordinated behavior patterns!")

# İSTEDİĞİNİZ ANALİZİ ÇALIŞTIRALIM!
if __name__ == "__main__":
    # Tümünü çalıştır
    run_all_advanced_queries()
    
    # Veya tek tek:
    # identify_super_users()
    # analyze_top_hashtags(25)
    # analyze_hashtag_cooccurrence()
    # analyze_temporal_patterns()
    # analyze_network_centrality()
    # find_hashtag_communities()