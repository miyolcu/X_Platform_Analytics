import sqlite3
import pandas as pd
import networkx as nx
import numpy as np
from collections import defaultdict, Counter
import re
import json
import pickle
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
import multiprocessing as mp
from multiprocessing import Pool, Manager, Queue
import threading
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import time
import os
import gc
import psutil

class MultiDatabaseTwitterGraphSystem:
    def __init__(self, base_path="E:/daily_databases"):
        self.base_path = base_path
        self.databases = [
            "tweets_19.db",
            "tweets_20.db", 
            "tweets_21.db",
            "tweets_22.db",
            "tweets_23.db",
            "tweets_24.db",
            "tweets_25.db"
        ]
        self.master_graph = nx.MultiDiGraph()
        self.stats = Manager().dict()
        self.progress = Manager().dict()
        self.error_log = Manager().list()
        
        # Performance monitoring
        self.start_time = None
        self.process_pool = None
        
        print(f"🚀 MULTI-DATABASE GRAPH SYSTEM İNİTİALİZED")
        print(f"📁 Base Path: {base_path}")
        print(f"💾 Databases: {len(self.databases)} adet")
        print(f"💪 CPU Cores: {mp.cpu_count()}")
        print(f"🧠 RAM: {psutil.virtual_memory().total // (1024**3)} GB")
        
    def check_databases(self):
        """Veritabanlarını kontrol et"""
        print("\n🔍 VERİTABANI KONTROLÜ...")
        print("=" * 50)
        
        valid_dbs = []
        total_size = 0
        
        for db_name in self.databases:
            db_path = os.path.join(self.base_path, db_name)
            if os.path.exists(db_path):
                size_gb = os.path.getsize(db_path) / (1024**3)
                total_size += size_gb
                valid_dbs.append(db_name)
                print(f"✅ {db_name}: {size_gb:.2f} GB")
            else:
                print(f"❌ {db_name}: Bulunamadı!")
        
        print(f"\n📊 Toplam: {len(valid_dbs)}/{len(self.databases)} DB - {total_size:.2f} GB")
        
        if len(valid_dbs) < 3:
            raise Exception("En az 3 veritabanı gerekli!")
            
        self.databases = valid_dbs
        return valid_dbs
    
    def analyze_single_database_structure(self, db_name):
        """Tek veritabanının yapısını analiz et"""
        db_path = os.path.join(self.base_path, db_name)
        
        try:
            conn = sqlite3.connect(db_path)
            
            # Table counts
            tables_info = {}
            
            # Tweets count
            try:
                tweet_count = pd.read_sql("SELECT COUNT(*) as count FROM tweets", conn).iloc[0]['count']
                tables_info['tweets'] = tweet_count
            except:
                tables_info['tweets'] = 0
                
            # Hashtags count
            try:
                hashtag_count = pd.read_sql("SELECT COUNT(*) as count FROM hashtags", conn).iloc[0]['count']
                tables_info['hashtags'] = hashtag_count
            except:
                tables_info['hashtags'] = 0
            
            # Date range
            try:
                date_query = "SELECT MIN(created_at) as min_date, MAX(created_at) as max_date FROM tweets"
                date_info = pd.read_sql(date_query, conn).iloc[0]
                tables_info['date_range'] = {
                    'min': date_info['min_date'],
                    'max': date_info['max_date']
                }
            except:
                tables_info['date_range'] = None
            
            conn.close()
            
            return {
                'database': db_name,
                'tables': tables_info,
                'status': 'success'
            }
            
        except Exception as e:
            return {
                'database': db_name,
                'error': str(e),
                'status': 'error'
            }
    
    def analyze_all_databases_parallel(self):
        """Tüm veritabanlarını paralel analiz et"""
        print(f"\n🔍 TÜM VERİTABANLARINI PARALEL ANALİZ EDİYOR...")
        print("=" * 60)
        
        with ProcessPoolExecutor(max_workers=min(len(self.databases), mp.cpu_count())) as executor:
            future_to_db = {executor.submit(self.analyze_single_database_structure, db): db 
                           for db in self.databases}
            
            results = {}
            for future in as_completed(future_to_db):
                db_name = future_to_db[future]
                try:
                    result = future.result()
                    results[db_name] = result
                    
                    if result['status'] == 'success':
                        tables = result['tables']
                        print(f"✅ {db_name}:")
                        print(f"   📊 Tweets: {tables['tweets']:,}")
                        print(f"   🏷️  Hashtags: {tables['hashtags']:,}")
                        if tables['date_range']:
                            print(f"   📅 Range: {tables['date_range']['min']} → {tables['date_range']['max']}")
                    else:
                        print(f"❌ {db_name}: {result['error']}")
                        
                except Exception as e:
                    print(f"❌ {db_name}: Exception - {str(e)}")
                    results[db_name] = {'status': 'error', 'error': str(e)}
        
        # Summary
        total_tweets = sum(r['tables']['tweets'] for r in results.values() 
                          if r['status'] == 'success')
        total_hashtags = sum(r['tables']['hashtags'] for r in results.values() 
                            if r['status'] == 'success')
        
        print(f"\n📈 TOPLAM İSTATİSTİKLER:")
        print(f"🐦 Tweets: {total_tweets:,}")
        print(f"🏷️  Hashtags: {total_hashtags:,}")
        print(f"✅ Başarılı DB: {sum(1 for r in results.values() if r['status'] == 'success')}")
        
        return results
    
    def extract_data_from_single_db(self, db_name, tweet_limit=None, user_limit=None):
        """Tek veritabanından veri çıkar"""
        db_path = os.path.join(self.base_path, db_name)
        
        try:
            conn = sqlite3.connect(db_path)
            
            print(f"🔄 {db_name} işleniyor...")
            
            # Users extraction
            user_query = """
            SELECT 
                user_id_str,
                user_name,
                user_screen_name,
                COUNT(*) as tweet_count,
                SUM(retweet_count) as total_retweets,
                SUM(favorite_count) as total_favorites,
                MIN(created_at) as first_tweet,
                MAX(created_at) as last_tweet
            FROM tweets 
            GROUP BY user_id_str, user_name, user_screen_name
            """
            
            if user_limit:
                user_query += f" LIMIT {user_limit}"
            
            users_df = pd.read_sql(user_query, conn)
            
            # Tweets extraction (top engaged tweets)
            tweet_query = """
            SELECT * FROM tweets
            ORDER BY (retweet_count + favorite_count) DESC
            """
            
            if tweet_limit:
                tweet_query += f" LIMIT {tweet_limit}"
            
            tweets_df = pd.read_sql(tweet_query, conn)
            
            # Hashtags extraction
            hashtag_query = """
            SELECT 
                hashtag_text,
                COUNT(*) as usage_count,
                COUNT(DISTINCT t.user_id_str) as unique_users
            FROM hashtags h
            JOIN tweets t ON h.tweet_id = t.id_str
            GROUP BY hashtag_text
            ORDER BY usage_count DESC
            """
            
            hashtags_df = pd.read_sql(hashtag_query, conn)
            
            # Co-occurrence data
            cooccur_query = """
            SELECT h1.hashtag_text as hashtag1, h2.hashtag_text as hashtag2, COUNT(*) as co_count
            FROM hashtags h1
            JOIN hashtags h2 ON h1.tweet_id = h2.tweet_id AND h1.hashtag_text < h2.hashtag_text
            GROUP BY h1.hashtag_text, h2.hashtag_text
            HAVING co_count >= 3
            ORDER BY co_count DESC
            LIMIT 10000
            """
            
            cooccur_df = pd.read_sql(cooccur_query, conn)
            
            conn.close()
            
            # Progress update
            self.progress[db_name] = {
                'status': 'completed',
                'users': len(users_df),
                'tweets': len(tweets_df),
                'hashtags': len(hashtags_df),
                'cooccur': len(cooccur_df),
                'timestamp': datetime.now().isoformat()
            }
            
            return {
                'database': db_name,
                'users': users_df,
                'tweets': tweets_df,
                'hashtags': hashtags_df,
                'cooccur': cooccur_df,
                'status': 'success'
            }
            
        except Exception as e:
            self.error_log.append(f"{db_name}: {str(e)}")
            self.progress[db_name] = {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
            return {
                'database': db_name,
                'status': 'error',
                'error': str(e)
            }
    
    def build_graph_from_database_data(self, db_data, year_prefix):
        """Veritabanı verisinden graph oluştur"""
        if db_data['status'] != 'success':
            return None
            
        graph = nx.MultiDiGraph()
        
        users_df = db_data['users']
        tweets_df = db_data['tweets']
        hashtags_df = db_data['hashtags']
        cooccur_df = db_data['cooccur']
        
        # USER nodes
        for _, user in users_df.iterrows():
            user_id = f"{year_prefix}_USER_{user['user_id_str']}"
            graph.add_node(user_id, 
                node_type='USER',
                year=year_prefix,
                user_id_str=user['user_id_str'],
                user_name=user['user_name'],
                user_screen_name=user['user_screen_name'],
                tweet_count=user['tweet_count'],
                total_retweets=user['total_retweets'] or 0,
                total_favorites=user['total_favorites'] or 0,
                influence_score=(user['total_retweets'] or 0) + (user['total_favorites'] or 0)
            )
        
        # TWEET nodes
        for _, tweet in tweets_df.iterrows():
            tweet_id = f"{year_prefix}_TWEET_{tweet['id_str']}"
            graph.add_node(tweet_id,
                node_type='TWEET',
                year=year_prefix,
                id_str=tweet['id_str'],
                created_at=tweet['created_at'],
                retweet_count=tweet['retweet_count'] or 0,
                favorite_count=tweet['favorite_count'] or 0,
                engagement_score=(tweet['retweet_count'] or 0) + (tweet['favorite_count'] or 0),
                lang=tweet['lang']
            )
            
            # USER -[POSTS]-> TWEET edge
            user_id = f"{year_prefix}_USER_{tweet['user_id_str']}"
            if graph.has_node(user_id):
                graph.add_edge(user_id, tweet_id,
                    relationship_type='POSTS',
                    timestamp=tweet['created_at'],
                    year=year_prefix
                )
        
        # HASHTAG nodes
        for _, hashtag in hashtags_df.iterrows():
            hashtag_id = f"HASHTAG_{hashtag['hashtag_text']}"  # No year prefix for hashtags - global
            graph.add_node(hashtag_id,
                node_type='HASHTAG',
                hashtag_text=hashtag['hashtag_text'],
                usage_count=hashtag['usage_count'],
                unique_users=hashtag['unique_users'],
                trending_score=hashtag['usage_count'] * hashtag['unique_users']
            )
        
        # HASHTAG co-occurrence edges
        for _, cooccur in cooccur_df.iterrows():
            hashtag1_id = f"HASHTAG_{cooccur['hashtag1']}"
            hashtag2_id = f"HASHTAG_{cooccur['hashtag2']}"
            
            if graph.has_node(hashtag1_id) and graph.has_node(hashtag2_id):
                graph.add_edge(hashtag1_id, hashtag2_id,
                    relationship_type='CO_OCCURS',
                    co_occurrence_count=cooccur['co_count'],
                    year=year_prefix,
                    weight=cooccur['co_count']
                )
                graph.add_edge(hashtag2_id, hashtag1_id,
                    relationship_type='CO_OCCURS',
                    co_occurrence_count=cooccur['co_count'],
                    year=year_prefix,
                    weight=cooccur['co_count']
                )
        
        return graph
    
    def merge_graphs(self, graph_list):
        """Grafları birleştir"""
        print(f"\n🔗 GRAFLARI BİRLEŞTİRİYOR...")
        print("=" * 30)
        
        master_graph = nx.MultiDiGraph()
        
        for i, graph in enumerate(graph_list):
            if graph is None:
                continue
                
            print(f"🔄 Graph {i+1}: {graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges")
            
            # Merge nodes
            for node, attrs in graph.nodes(data=True):
                if master_graph.has_node(node):
                    # Merge attributes for existing nodes (hashtags mainly)
                    existing_attrs = master_graph.nodes[node]
                    if attrs.get('usage_count', 0) > existing_attrs.get('usage_count', 0):
                        master_graph.nodes[node].update(attrs)
                else:
                    master_graph.add_node(node, **attrs)
            
            # Merge edges
            for u, v, key, attrs in graph.edges(data=True, keys=True):
                master_graph.add_edge(u, v, key=key, **attrs)
        
        print(f"✅ Master Graph: {master_graph.number_of_nodes():,} nodes, {master_graph.number_of_edges():,} edges")
        
        return master_graph
    
    def monitor_progress(self):
        """İşlem durumunu izle"""
        while True:
            time.sleep(5)
            
            completed = sum(1 for status in self.progress.values() 
                          if status.get('status') == 'completed')
            total = len(self.databases)
            
            if completed == total:
                break
                
            print(f"📊 Progress: {completed}/{total} databases completed")
            
            # RAM usage
            ram_usage = psutil.virtual_memory().percent
            print(f"🧠 RAM Usage: {ram_usage:.1f}%")
            
            if ram_usage > 85:
                print("⚠️  HIGH RAM USAGE!")
    
    def build_mega_graph(self, tweet_limit_per_db=50000, user_limit_per_db=25000, max_workers=None):
        """MEGA GRAPH OLUŞTUR - Tüm 7 veritabanı"""
        print(f"\n🚀 MEGA GRAPH SİSTEMİ BAŞLATILIYOR...")
        print("=" * 70)
        
        self.start_time = datetime.now()
        
        if max_workers is None:
            max_workers = min(len(self.databases), mp.cpu_count())
        
        print(f"⚡ Max Workers: {max_workers}")
        print(f"📊 Tweet Limit per DB: {tweet_limit_per_db:,}")
        print(f"👥 User Limit per DB: {user_limit_per_db:,}")
        
        # Start progress monitoring in background
        progress_thread = threading.Thread(target=self.monitor_progress, daemon=True)
        progress_thread.start()
        
        # Extract data from all databases in parallel
        print(f"\n🔄 VERİ ÇIKARMA AŞAMASI (Paralel)...")
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            future_to_db = {
                executor.submit(self.extract_data_from_single_db, db, tweet_limit_per_db, user_limit_per_db): db 
                for db in self.databases
            }
            
            database_results = {}
            for future in as_completed(future_to_db):
                db_name = future_to_db[future]
                try:
                    result = future.result()
                    database_results[db_name] = result
                    
                    if result['status'] == 'success':
                        print(f"✅ {db_name} tamamlandı!")
                    else:
                        print(f"❌ {db_name} başarısız: {result.get('error', 'Unknown error')}")
                        
                except Exception as e:
                    print(f"❌ {db_name} exception: {str(e)}")
                    database_results[db_name] = {'status': 'error', 'error': str(e)}
        
        # Build individual graphs
        print(f"\n🏗️  GRAPH OLUŞTURMA AŞAMASI...")
        
        graphs = []
        for db_name in self.databases:
            if db_name in database_results and database_results[db_name]['status'] == 'success':
                year = db_name.split('_')[1]  # tweets_24.db -> 24
                graph = self.build_graph_from_database_data(database_results[db_name], year)
                if graph:
                    graphs.append(graph)
                    print(f"✅ {db_name} graph oluşturuldu: {graph.number_of_nodes()} nodes")
        
        # Merge all graphs
        self.master_graph = self.merge_graphs(graphs)
        
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        print(f"\n🎉 MEGA GRAPH TAMAMLANDI!")
        print(f"⏱️  Süre: {duration:.1f} saniye ({duration/60:.1f} dakika)")
        print(f"📊 Final Graph Stats:")
        print(f"   🔵 Nodes: {self.master_graph.number_of_nodes():,}")
        print(f"   🔗 Edges: {self.master_graph.number_of_edges():,}")
        
        # Memory cleanup
        del database_results
        del graphs
        gc.collect()
        
        return self.master_graph
    
    def analyze_temporal_patterns(self):
        """Zaman bazlı pattern analizi"""
        print(f"\n📅 TEMPORAL PATTERN ANALİZİ...")
        print("=" * 40)
        
        # Year-wise node counts
        year_stats = defaultdict(lambda: {'users': 0, 'tweets': 0, 'hashtags': 0})
        
        for node, attrs in self.master_graph.nodes(data=True):
            node_type = attrs.get('node_type', 'unknown')
            year = attrs.get('year', 'unknown')
            
            if year != 'unknown':
                year_stats[year][node_type.lower() + 's'] += 1
        
        print(f"📊 YEAR-WISE BREAKDOWN:")
        for year in sorted(year_stats.keys()):
            stats = year_stats[year]
            print(f"  20{year}: {stats['users']:,} users, {stats['tweets']:,} tweets")
        
        return dict(year_stats)
    
    def find_cross_year_patterns(self):
        """Yıllar arası pattern'leri bul"""
        print(f"\n🔍 CROSS-YEAR PATTERN ANALİZİ...")
        print("=" * 40)
        
        # Hashtag evolution over years
        hashtag_years = defaultdict(set)
        
        for u, v, attrs in self.master_graph.edges(data=True):
            if attrs.get('relationship_type') == 'CO_OCCURS':
                year = attrs.get('year')
                if year and self.master_graph.nodes[u].get('node_type') == 'HASHTAG':
                    hashtag_text = self.master_graph.nodes[u].get('hashtag_text')
                    if hashtag_text:
                        hashtag_years[hashtag_text].add(year)
        
        # Multi-year hashtags
        persistent_hashtags = {tag: years for tag, years in hashtag_years.items() 
                              if len(years) >= 3}
        
        print(f"🏷️  PERSISTENT HASHTAGS (3+ years):")
        for tag, years in sorted(persistent_hashtags.items(), key=lambda x: len(x[1]), reverse=True)[:10]:
            print(f"  #{tag}: {sorted(years)} ({len(years)} years)")
        
        return persistent_hashtags
    
    def save_mega_graph(self, filename="twitter_mega_graph_2019_2025.gpickle"):
        """MEGA GRAPH'ı kaydet"""
        print(f"\n💾 MEGA GRAPH KAYDEDİLİYOR...")
        
        # Main graph
        nx.write_gpickle(self.master_graph, filename)
        
        # Metadata
        metadata = {
            'databases_processed': self.databases,
            'node_count': self.master_graph.number_of_nodes(),
            'edge_count': self.master_graph.number_of_edges(),
            'processing_time': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            'created_at': datetime.now().isoformat(),
            'system_specs': {
                'cpu_count': mp.cpu_count(),
                'ram_gb': psutil.virtual_memory().total // (1024**3)
            },
            'progress_log': dict(self.progress),
            'errors': list(self.error_log)
        }
        
        with open(f"{filename}_metadata.json", 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        file_size = os.path.getsize(filename) / (1024**2)  # MB
        print(f"✅ Kaydedildi: {filename} ({file_size:.1f} MB)")
        print(f"📋 Metadata: {filename}_metadata.json")
        
        return filename

# MAIN EXECUTION
if __name__ == "__main__":
    try:
        print("🚀 MULTI-DATABASE TWITTER GRAPH SYSTEM")
        print("=" * 80)
        print("💪 TARGET: 2019-2025 Twitter Data → Unified Temporal Graph Network")
        print("🖥️  SYSTEM: Dual Xeon + 128GB RAM → FULL POWER MODE!")
        print("=" * 80)
        
        # Initialize system
        mega_system = MultiDatabaseTwitterGraphSystem("E:/daily_databases")
        
        # Check databases
        valid_dbs = mega_system.check_databases()
        
        # Quick analysis of all databases
        db_analysis = mega_system.analyze_all_databases_parallel()
        
        # BUILD THE 7-DAY MEGA GRAPH!!!
        print(f"\n" + "🔥" * 50)
        print("🚀 BUILDING 7-DAY MEGA GRAPH - FULL POWER UNLEASHED!")
        print("🔥" * 50)
        
        mega_graph = mega_system.build_mega_graph(
            tweet_limit_per_db=100000,  # 100K tweets per day = 700K total tweets
            user_limit_per_db=50000,    # 50K users per day = 350K total users  
            max_workers=mp.cpu_count()  # Use all cores!
        )
        
        # 7-DAY EVOLUTION ANALYSIS
        print(f"\n" + "📅" * 50)
        print("📊 7-DAY NETWORK EVOLUTION ANALYSIS")
        print("📅" * 50)
        
        # Analyze daily evolution
        daily_evolution = mega_system.analyze_daily_evolution()
        
        # Hashtag lifecycle analysis
        hashtag_lifecycle = mega_system.analyze_hashtag_lifecycle()
        
        # Hourly activity patterns  
        hourly_patterns = mega_system.analyze_hourly_patterns()
        
        # Cross-day user persistence
        persistent_users = mega_system.find_cross_day_users()
        
        # Save the mega graph
        filename = mega_system.save_mega_graph("twitter_7day_evolution_graph.gpickle")
        
        print(f"\n" + "🎉" * 50)
        print("✅ 7-DAY MEGA GRAPH SYSTEM COMPLETED SUCCESSFULLY!")
        print(f"📊 FINAL STATS:")
        print(f"   📅 Days: 7 consecutive days")
        print(f"   🔵 Nodes: {mega_graph.number_of_nodes():,}")
        print(f"   🔗 Edges: {mega_graph.number_of_edges():,}")
        print(f"   💾 Saved as: {filename}")
        print("🎉" * 50)
        
        print(f"\n🎯 7-DAY ANALYSIS CAPABILITIES:")
        print("1. 📈 Daily network growth/decline patterns")
        print("2. 🏷️  Hashtag trending lifecycle (birth → peak → decline)")  
        print("3. 👥 User retention across days")
        print("4. 🕐 Hourly activity rhythms")
        print("5. 🌊 Viral content propagation waves")
        print("6. 📊 Cross-day influence evolution")
        print("7. 🔍 Real-time trend emergence detection")
        
    except Exception as e:
        print(f"❌ MEGA SYSTEM ERROR: {str(e)}")
        import traceback
        traceback.print_exc()