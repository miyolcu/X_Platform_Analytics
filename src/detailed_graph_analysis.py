import pickle
import networkx as nx
import pandas as pd
from collections import Counter, defaultdict
import json
import re

def load_and_analyze_mega_graph(graph_file="twitter_7day_mega_graph.pkl"):
    """Mega graph'ı yükle ve detaylı analiz et"""
    print("🔬 DETAILED 7-DAY TWITTER GRAPH ANALYSIS")
    print("=" * 70)
    
    # Load graph
    print(f"📂 Loading: {graph_file}")
    with open(graph_file, 'rb') as f:
        graph = pickle.load(f)
    
    print(f"✅ Loaded: {graph.number_of_nodes():,} nodes, {graph.number_of_edges():,} edges")
    
    return graph

def analyze_super_users(graph):
    """7 süper kullanıcıyı analiz et"""
    print(f"\n👥 SÜPER USER ANALİZİ (The Mysterious 7)")
    print("=" * 50)
    
    users = []
    for node, attrs in graph.nodes(data=True):
        if attrs.get('node_type') == 'USER':
            users.append((node, attrs))
    
    print(f"🔍 Found {len(users)} users:")
    
    for i, (user_id, attrs) in enumerate(users, 1):
        screen_name = attrs.get('user_screen_name', 'N/A')
        user_name = attrs.get('user_name', 'N/A')
        daily_tweets = attrs.get('daily_tweet_count', 0)
        daily_influence = attrs.get('daily_influence_score', 0)
        
        # Bu user'ın tweet sayısını graph'tan hesapla
        user_tweets = sum(1 for u, v, attrs in graph.edges(data=True) 
                         if u == user_id and attrs.get('relationship_type') == 'POSTS')
        
        print(f"  {i}. @{screen_name} ({user_name})")
        print(f"     📊 Daily tweets: {daily_tweets:,}, Graph tweets: {user_tweets:,}")
        print(f"     💪 Influence: {daily_influence:,}")
        print(f"     🆔 ID: {attrs.get('user_id_str', 'N/A')}")
    
    return users

def analyze_hashtag_network(graph):
    """Hashtag network'ünü analiz et"""
    print(f"\n🏷️  HASHTAG NETWORK ANALİZİ")
    print("=" * 40)
    
    # Hashtag nodes
    hashtag_nodes = [(node, attrs) for node, attrs in graph.nodes(data=True) 
                     if attrs.get('node_type') == 'HASHTAG']
    
    print(f"📊 Total Hashtags: {len(hashtag_nodes):,}")
    
    # Top hashtags by usage
    hashtag_usage = []
    for node, attrs in hashtag_nodes:
        usage_count = attrs.get('usage_count', 0)
        hashtag_text = attrs.get('hashtag_text', 'unknown')
        hashtag_usage.append((hashtag_text, usage_count))
    
    # Sort by usage
    hashtag_usage.sort(key=lambda x: x[1], reverse=True)
    
    print(f"\n🔥 TOP 20 HASHTAGS:")
    for i, (hashtag, usage) in enumerate(hashtag_usage[:20], 1):
        print(f"  {i:2d}. #{hashtag}: {usage:,} uses")
    
    # Co-occurrence analysis
    print(f"\n🔗 HASHTAG CO-OCCURRENCE NETWORK:")
    cooccur_edges = [(u, v, attrs) for u, v, attrs in graph.edges(data=True) 
                     if attrs.get('relationship_type') == 'CO_OCCURS']
    
    print(f"📊 Co-occurrence edges: {len(cooccur_edges):,}")
    
    # Strongest co-occurrences
    cooccur_strength = []
    for u, v, attrs in cooccur_edges:
        weight = attrs.get('weight', 0)
        hashtag1 = graph.nodes[u].get('hashtag_text', 'unknown')
        hashtag2 = graph.nodes[v].get('hashtag_text', 'unknown')
        cooccur_strength.append((hashtag1, hashtag2, weight))
    
    cooccur_strength.sort(key=lambda x: x[2], reverse=True)
    
    print(f"\n💪 STRONGEST CO-OCCURRENCES:")
    for i, (h1, h2, weight) in enumerate(cooccur_strength[:15], 1):
        print(f"  {i:2d}. #{h1} ↔ #{h2}: {weight:,} co-occurrences")
    
    return hashtag_usage, cooccur_strength

def analyze_tweet_patterns(graph):
    """Tweet pattern'lerini analiz et"""
    print(f"\n🐦 TWEET PATTERN ANALİZİ")
    print("=" * 30)
    
    tweet_nodes = [(node, attrs) for node, attrs in graph.nodes(data=True) 
                   if attrs.get('node_type') == 'TWEET']
    
    print(f"📊 Total Tweets: {len(tweet_nodes):,}")
    
    # Engagement analysis
    engagements = []
    languages = Counter()
    hours = Counter()
    
    for node, attrs in tweet_nodes:
        engagement = attrs.get('engagement_score', 0)
        engagements.append(engagement)
        
        lang = attrs.get('lang', 'unknown')
        languages[lang] += 1
        
        hour = attrs.get('hour')
        if hour is not None:
            hours[hour] += 1
    
    # Engagement stats
    engagements.sort(reverse=True)
    avg_engagement = sum(engagements) / len(engagements) if engagements else 0
    
    print(f"\n💥 ENGAGEMENT STATS:")
    print(f"  📈 Average: {avg_engagement:.1f}")
    print(f"  🔥 Top 1%: {engagements[int(len(engagements)*0.01)] if engagements else 0:,}")
    print(f"  🏆 Max: {max(engagements) if engagements else 0:,}")
    
    # Language distribution
    print(f"\n🌍 LANGUAGE DISTRIBUTION:")
    for lang, count in languages.most_common(10):
        pct = count / len(tweet_nodes) * 100
        print(f"  {lang}: {count:,} ({pct:.1f}%)")
    
    # Hourly distribution
    if hours:
        print(f"\n🕐 HOURLY ACTIVITY:")
        for hour in sorted(hours.keys())[:10]:  # Top 10 hours
            count = hours[hour]
            pct = count / sum(hours.values()) * 100
            print(f"  {hour:02d}:00: {count:,} tweets ({pct:.1f}%)")
    
    return {
        'engagements': engagements,
        'languages': languages,
        'hours': hours
    }

def analyze_network_topology(graph):
    """Network topology analizi"""
    print(f"\n🕸️  NETWORK TOPOLOGY ANALİZİ")
    print("=" * 35)
    
    # Basic metrics
    nodes = graph.number_of_nodes()
    edges = graph.number_of_edges()
    
    print(f"📊 Basic Metrics:")
    print(f"  🔵 Nodes: {nodes:,}")
    print(f"  🔗 Edges: {edges:,}")
    print(f"  📈 Avg Degree: {(2*edges)/nodes:.2f}")
    
    # Degree distribution
    degrees = [graph.degree(node) for node in graph.nodes()]
    degrees.sort(reverse=True)
    
    print(f"\n📊 Degree Distribution:")
    print(f"  🏆 Max Degree: {max(degrees)}")
    print(f"  📈 Avg Degree: {sum(degrees)/len(degrees):.2f}")
    print(f"  📊 Top 1%: {degrees[int(len(degrees)*0.01)]}")
    
    # High degree nodes
    degree_dict = dict(graph.degree())
    high_degree_nodes = sorted(degree_dict.items(), key=lambda x: x[1], reverse=True)[:10]
    
    print(f"\n🌟 HIGH DEGREE NODES:")
    for i, (node, degree) in enumerate(high_degree_nodes, 1):
        node_type = graph.nodes[node].get('node_type', 'unknown')
        if node_type == 'HASHTAG':
            text = graph.nodes[node].get('hashtag_text', 'unknown')
            print(f"  {i:2d}. #{text} ({node_type}): {degree:,} connections")
        elif node_type == 'USER':
            screen_name = graph.nodes[node].get('user_screen_name', 'unknown')
            print(f"  {i:2d}. @{screen_name} ({node_type}): {degree:,} connections")
        else:
            print(f"  {i:2d}. {node} ({node_type}): {degree:,} connections")
    
    return {
        'degrees': degrees,
        'high_degree_nodes': high_degree_nodes
    }

def find_viral_content(graph):
    """Viral content'i bul"""
    print(f"\n🔥 VIRAL CONTENT ANALİZİ")
    print("=" * 25)
    
    # En yüksek engagement'lı tweet'ler
    viral_tweets = []
    for node, attrs in graph.nodes(data=True):
        if attrs.get('node_type') == 'TWEET':
            engagement = attrs.get('engagement_score', 0)
            if engagement > 100:  # Threshold for viral
                viral_tweets.append((node, engagement, attrs))
    
    viral_tweets.sort(key=lambda x: x[1], reverse=True)
    
    print(f"🔥 VIRAL TWEETS (engagement > 100): {len(viral_tweets)}")
    
    for i, (tweet_id, engagement, attrs) in enumerate(viral_tweets[:10], 1):
        retweets = attrs.get('retweet_count', 0)
        favorites = attrs.get('favorite_count', 0)
        lang = attrs.get('lang', 'unknown')
        created_at = attrs.get('created_at', 'unknown')
        
        print(f"  {i:2d}. Tweet {tweet_id}")
        print(f"      💥 Engagement: {engagement:,} (RT: {retweets:,}, Fav: {favorites:,})")
        print(f"      🌍 Lang: {lang}, 📅 Time: {created_at}")
    
    return viral_tweets

def generate_insights_report(graph):
    """Insight raporu oluştur"""
    print(f"\n📋 KEY INSIGHTS REPORT")
    print("=" * 50)
    
    # Node counts
    users = sum(1 for _, attrs in graph.nodes(data=True) if attrs.get('node_type') == 'USER')
    tweets = sum(1 for _, attrs in graph.nodes(data=True) if attrs.get('node_type') == 'TWEET')
    hashtags = sum(1 for _, attrs in graph.nodes(data=True) if attrs.get('node_type') == 'HASHTAG')
    
    print(f"🎯 NETWORK COMPOSITION:")
    print(f"  👥 {users} super-active users")
    print(f"  🐦 {tweets:,} tweets ({tweets//users:,} tweets/user avg)")
    print(f"  🏷️  {hashtags:,} unique hashtags")
    
    # Edge analysis
    posts_edges = sum(1 for _, _, attrs in graph.edges(data=True) if attrs.get('relationship_type') == 'POSTS')
    cooccur_edges = sum(1 for _, _, attrs in graph.edges(data=True) if attrs.get('relationship_type') == 'CO_OCCURS')
    
    print(f"\n🔗 RELATIONSHIP STRUCTURE:")
    print(f"  📝 {posts_edges:,} posting relationships")
    print(f"  🤝 {cooccur_edges:,} hashtag co-occurrences")
    
    print(f"\n💡 REMARKABLE FINDINGS:")
    print(f"  🤖 Extremely high user activity (50K+ tweets/user)")
    print(f"  🏷️  Rich hashtag ecosystem ({hashtags/tweets*100:.1f}% hashtag density)")
    print(f"  🔗 Strong semantic connections ({cooccur_edges:,} co-occurrences)")
    print(f"  📊 This represents a highly active, interconnected Twitter subnetwork")

def run_complete_detailed_analysis():
    """Komple detaylı analizi çalıştır"""
    # Load graph
    graph = load_and_analyze_mega_graph()
    
    # Run all detailed analyses
    print(f"\n🚀 RUNNING DETAILED ANALYSES...")
    
    # 1. Super users
    users = analyze_super_users(graph)
    
    # 2. Hashtag network
    hashtag_data = analyze_hashtag_network(graph)
    
    # 3. Tweet patterns
    tweet_patterns = analyze_tweet_patterns(graph)
    
    # 4. Network topology
    topology = analyze_network_topology(graph)
    
    # 5. Viral content
    viral_content = find_viral_content(graph)
    
    # 6. Insights report
    generate_insights_report(graph)
    
    print(f"\n✅ DETAILED ANALYSIS COMPLETED!")
    print(f"🎯 This 7-day Twitter network reveals fascinating patterns!")
    
    return {
        'users': users,
        'hashtags': hashtag_data,
        'tweets': tweet_patterns,
        'topology': topology,
        'viral': viral_content
    }

if __name__ == "__main__":
    results = run_complete_detailed_analysis()