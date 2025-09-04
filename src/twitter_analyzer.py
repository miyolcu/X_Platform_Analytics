import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import re
from datetime import datetime
import json

class TwitterDBAnalyzer:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.tables = {}
        
    def explore_database_structure(self):
        """Veritabanı yapısını keşfet"""
        print("🔍 VERİTABANI YAPISINI KEŞFEDİYOR...")
        print("=" * 50)
        
        # Tablo isimlerini al
        tables_query = "SELECT name FROM sqlite_master WHERE type='table'"
        table_names = pd.read_sql(tables_query, self.conn)
        print(f"📊 Bulunan Tablolar ({len(table_names)} adet):")
        for table in table_names['name']:
            print(f"  - {table}")
        
        # Her tablo için yapıyı incele
        for table_name in table_names['name']:
            print(f"\n🏗️  {table_name.upper()} TABLOSU:")
            
            # Tablo şemasını al
            schema_query = f"PRAGMA table_info({table_name})"
            schema = pd.read_sql(schema_query, self.conn)
            print("  Sütunlar:")
            for _, row in schema.iterrows():
                print(f"    {row['name']} ({row['type']}) - {'NULL' if row['notnull'] == 0 else 'NOT NULL'}")
            
            # Toplam kayıt sayısı
            count_query = f"SELECT COUNT(*) as total FROM {table_name}"
            total_count = pd.read_sql(count_query, self.conn).iloc[0]['total']
            print(f"  📈 Toplam Kayıt: {total_count:,}")
            
        return table_names['name'].tolist()
    
    def analyze_tweets_sample(self, limit=5000):
        """Tweet verilerini analiz et"""
        print(f"\n🐦 TWEET ANALİZİ (İlk {limit} kayıt):")
        print("=" * 50)
        
        # Tweet tablosunu bul (farklı isimde olabilir)
        possible_tweet_tables = ['tweets', 'tweet', 'posts', 'messages']
        tweet_table = None
        
        for table in possible_tweet_tables:
            try:
                test_query = f"SELECT COUNT(*) FROM {table} LIMIT 1"
                pd.read_sql(test_query, self.conn)
                tweet_table = table
                break
            except:
                continue
        
        if not tweet_table:
            print("❌ Tweet tablosu bulunamadı!")
            return None
            
        # İlk 5000 tweet'i al
        tweets_query = f"""
        SELECT * FROM {tweet_table} 
        ORDER BY RANDOM() 
        LIMIT {limit}
        """
        tweets_df = pd.read_sql(tweets_query, self.conn)
        
        print(f"✅ {len(tweets_df)} tweet yüklendi")
        print(f"📊 Sütunlar: {list(tweets_df.columns)}")
        
        # Temel istatistikler
        self.analyze_basic_stats(tweets_df, "TWEETS")
        
        # Metin analizi (eğer content/text sütunu varsa)
        text_columns = [col for col in tweets_df.columns if any(keyword in col.lower() 
                       for keyword in ['text', 'content', 'tweet', 'message', 'body'])]
        
        if text_columns:
            self.analyze_text_content(tweets_df, text_columns[0])
        
        # Zaman analizi
        time_columns = [col for col in tweets_df.columns if any(keyword in col.lower() 
                       for keyword in ['time', 'date', 'created', 'timestamp'])]
        
        if time_columns:
            self.analyze_temporal_patterns(tweets_df, time_columns[0])
            
        return tweets_df
    
    def analyze_basic_stats(self, df, table_name):
        """Temel istatistikleri analiz et"""
        print(f"\n📈 {table_name} - TEMEL İSTATİSTİKLER:")
        print("-" * 30)
        print(f"Toplam Kayıt: {len(df)}")
        print(f"Sütun Sayısı: {len(df.columns)}")
        
        # Eksik değerler
        print(f"\n🔍 Eksik Değerler:")
        missing = df.isnull().sum()
        for col, miss_count in missing.items():
            if miss_count > 0:
                print(f"  {col}: {miss_count} ({miss_count/len(df)*100:.1f}%)")
        
        # Numerik sütunlar için istatistikler
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            print(f"\n📊 Numerik Sütun İstatistikleri:")
            print(df[numeric_cols].describe())
    
    def analyze_text_content(self, df, text_column):
        """Metin içeriği analizi"""
        print(f"\n📝 METİN ANALİZİ ({text_column}):")
        print("-" * 30)
        
        # Boş olmayan metinler
        texts = df[text_column].dropna().astype(str)
        
        if len(texts) == 0:
            print("❌ Analiz edilecek metin bulunamadı")
            return
        
        # Metin uzunlukları
        text_lengths = texts.str.len()
        print(f"📏 Metin Uzunlukları:")
        print(f"  Ortalama: {text_lengths.mean():.1f} karakter")
        print(f"  Medyan: {text_lengths.median():.1f} karakter")
        print(f"  Min: {text_lengths.min()} karakter")
        print(f"  Max: {text_lengths.max()} karakter")
        
        # Hashtag analizi
        hashtags = []
        for text in texts:
            hashtags.extend(re.findall(r'#\w+', text.lower()))
        
        if hashtags:
            hashtag_counts = Counter(hashtags)
            print(f"\n🏷️  En Popüler Hashtagler (Top 10):")
            for hashtag, count in hashtag_counts.most_common(10):
                print(f"  {hashtag}: {count}")
        
        # Mention analizi
        mentions = []
        for text in texts:
            mentions.extend(re.findall(r'@\w+', text.lower()))
        
        if mentions:
            mention_counts = Counter(mentions)
            print(f"\n👥 En Çok Mention Edilenler (Top 10):")
            for mention, count in mention_counts.most_common(10):
                print(f"  {mention}: {count}")
        
        # URL analizi
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        url_count = sum(1 for text in texts if re.search(url_pattern, text))
        print(f"\n🔗 URL İçeren Tweetler: {url_count} ({url_count/len(texts)*100:.1f}%)")
    
    def analyze_temporal_patterns(self, df, time_column):
        """Zaman desenlerini analiz et"""
        print(f"\n⏰ ZAMAN ANALİZİ ({time_column}):")
        print("-" * 30)
        
        try:
            # Zaman sütununu datetime'a çevir
            df[time_column] = pd.to_datetime(df[time_column], errors='coerce')
            valid_times = df[time_column].dropna()
            
            if len(valid_times) == 0:
                print("❌ Geçerli zaman verisi bulunamadı")
                return
            
            # Zaman aralığı
            print(f"📅 Zaman Aralığı:")
            print(f"  En Eski: {valid_times.min()}")
            print(f"  En Yeni: {valid_times.max()}")
            print(f"  Toplam Süre: {(valid_times.max() - valid_times.min()).days} gün")
            
            # Saatlik dağılım
            hourly = valid_times.dt.hour.value_counts().sort_index()
            print(f"\n🕐 En Aktif Saatler:")
            for hour in hourly.head(5).index:
                print(f"  {hour:02d}:00 - {hourly[hour]} tweet")
            
            # Günlük dağılım
            daily = valid_times.dt.day_name().value_counts()
            print(f"\n📅 En Aktif Günler:")
            for day in daily.head(3).index:
                print(f"  {day}: {daily[day]} tweet")
                
        except Exception as e:
            print(f"❌ Zaman analizi hatası: {e}")
    
    def analyze_users_sample(self, limit=5000):
        """Kullanıcı verilerini analiz et"""
        print(f"\n👤 KULLANICI ANALİZİ (İlk {limit} kayıt):")
        print("=" * 50)
        
        # User tablosunu bul
        possible_user_tables = ['users', 'user', 'profiles', 'accounts']
        user_table = None
        
        for table in possible_user_tables:
            try:
                test_query = f"SELECT COUNT(*) FROM {table} LIMIT 1"
                pd.read_sql(test_query, self.conn)
                user_table = table
                break
            except:
                continue
        
        if not user_table:
            print("❌ Kullanıcı tablosu bulunamadı!")
            return None
        
        users_query = f"SELECT * FROM {user_table} LIMIT {limit}"
        users_df = pd.read_sql(users_query, self.conn)
        
        print(f"✅ {len(users_df)} kullanıcı yüklendi")
        
        self.analyze_basic_stats(users_df, "USERS")
        
        return users_df
    
    def generate_graph_schema_suggestion(self, tweets_df, users_df=None):
        """Graph şeması önerisi oluştur"""
        print(f"\n🕸️  GRAPH ŞEMASI ÖNERİSİ:")
        print("=" * 50)
        
        # Tweet node özellikleri
        tweet_props = list(tweets_df.columns)
        print(f"📄 TWEET Node Properties:")
        for prop in tweet_props:
            print(f"  - {prop}")
        
        if users_df is not None:
            user_props = list(users_df.columns)
            print(f"\n👤 USER Node Properties:")
            for prop in user_props:
                print(f"  - {prop}")
        
        print(f"\n🔗 Önerilen Relations:")
        print("  - USER -[POSTS]-> TWEET")
        print("  - TWEET -[CONTAINS]-> HASHTAG")
        print("  - USER -[USES]-> HASHTAG")
        print("  - USER -[MENTIONS]-> USER")
        print("  - USER -[RETWEETS]-> TWEET")
        print("  - TWEET -[REPLIES_TO]-> TWEET")
        print("  - HASHTAG -[CO_OCCURS]-> HASHTAG")
    
    def run_full_analysis(self, sample_size=5000):
        """Tam analizi çalıştır"""
        print("🚀 TWITTER VERİTABANI ANALİZ SİSTEMİ")
        print("=" * 60)
        
        # 1. Veritabanı yapısını keşfet
        table_names = self.explore_database_structure()
        
        # 2. Tweet analizini çalıştır
        tweets_df = self.analyze_tweets_sample(sample_size)
        
        # 3. Kullanıcı analizini çalıştır
        users_df = self.analyze_users_sample(sample_size)
        
        # 4. Graph şeması önerisi
        if tweets_df is not None:
            self.generate_graph_schema_suggestion(tweets_df, users_df)
        
        print(f"\n✅ ANALİZ TAMAMLANDI!")
        print(f"Sonraki adım: Graph sistemini kurmaya hazırsınız!")
        
        return {
            'tables': table_names,
            'tweets': tweets_df,
            'users': users_df
        }
    
    def close(self):
        """Bağlantıyı kapat"""
        self.conn.close()

# KULLANIM ÖRNEĞİ:
if __name__ == "__main__":
    # Veritabanı yolunu güncelleyin
    DB_PATH = "E:/daily_databases/tweets_24.db"  # Kendi yolunuzu yazın
    
    try:
        # Analyzer'ı başlat
        analyzer = TwitterDBAnalyzer(DB_PATH)
        
        # Tam analizi çalıştır
        results = analyzer.run_full_analysis(sample_size=5000)
        
        # Bağlantıyı kapat
        analyzer.close()
        
        print(f"\n🎯 SONRAKİ ADIMLAR:")
        print("1. Bu analiz sonuçlarına göre graph şemasını finalleştirin")
        print("2. ETL pipeline kodunu yazın")
        print("3. NetworkX ile graph sistemini kurun")
        print("4. Query interface'ini hazırlayın")
        
    except Exception as e:
        print(f"❌ Hata: {e}")
        print("Veritabanı yolunu kontrol edin!")