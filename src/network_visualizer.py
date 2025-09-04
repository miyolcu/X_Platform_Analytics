import pickle
import networkx as nx
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from collections import Counter, defaultdict
import numpy as np
from wordcloud import WordCloud
import warnings
warnings.filterwarnings('ignore')

class TwitterNetworkVisualizer:
    def __init__(self, graph_file="twitter_7day_mega_graph.pkl"):
        """Network görselleştirici"""
        print("🎨 TWITTER NETWORK VISUALIZER")
        print("=" * 40)
        
        # Load graph
        with open(graph_file, 'rb') as f:
            self.graph = pickle.load(f)
        
        print(f"✅ Graph loaded: {self.graph.number_of_nodes():,} nodes")
        
        # Set style
        plt.style.use('dark_background')
        sns.set_palette("husl")
    
    def create_topic_distribution_pie(self):
        """Topic dağılım pasta grafiği"""
        print("🥧 Creating topic distribution pie chart...")
        
        # Topic'leri hashtag'lerden çıkar
        topics = {
            'Gaza/Palestine': ['genocidsupporters', 'palestinegenocide', 'letgazababieslive', 
                             'israelterorrist', 'forpalestine', 'gazze', 'gaza', 'filistin'],
            'Turkish Politics': ['3308', 'çırakstajyer', 'akparti', 'mülakat', 'öğretmen', 'tescil'],
            'Sports (Galatasaray)': ['gsv', 'galatasaray', 'ucl', 'championsleague', 'futbol'],
            'TV Drama': ['adımfarah', 'enginakyürek', 'demetözdemir', 'fahir', 'kızılcık'],
            'Finance/Crypto': ['bist', 'borsa', 'thyao', 'sasa', 'astor', 'bitcoin'],
            'Other': []
        }
        
        topic_counts = {topic: 0 for topic in topics.keys()}
        
        for node, attrs in self.graph.nodes(data=True):
            if attrs.get('node_type') == 'HASHTAG':
                hashtag_text = attrs.get('hashtag_text', '').lower()
                usage_count = attrs.get('usage_count', 0)
                
                assigned = False
                for topic, keywords in topics.items():
                    if any(keyword in hashtag_text for keyword in keywords):
                        topic_counts[topic] += usage_count
                        assigned = True
                        break
                
                if not assigned:
                    topic_counts['Other'] += usage_count
        
        # Remove empty categories
        topic_counts = {k: v for k, v in topic_counts.items() if v > 0}
        
        # Create pie chart
        fig, ax = plt.subplots(figsize=(12, 8))
        colors = ['#ff6b6b', '#4ecdc4', '#feca57', '#9c27b0', '#45b7d1', '#26de81']
        
        wedges, texts, autotexts = ax.pie(
            topic_counts.values(), 
            labels=topic_counts.keys(),
            autopct='%1.1f%%',
            colors=colors,
            startangle=90,
            textprops={'fontsize': 11, 'color': 'white'}
        )
        
        # Beautify
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
        
        ax.set_title('🎯 Topic Distribution in 7-Day Network', 
                    fontsize=16, fontweight='bold', color='white', pad=20)
        
        plt.tight_layout()
        plt.savefig('topic_distribution.png', dpi=300, bbox_inches='tight', 
                    facecolor='#1a1a1a', edgecolor='none')
        plt.show()
        
        return topic_counts
    
    def create_hashtag_usage_bar(self, top_n=20):
        """Top hashtag'lerin kullanım grafiği"""
        print(f"📊 Creating top {top_n} hashtag usage chart...")
        
        # Hashtag usage'ı topla
        hashtag_usage = []
        for node, attrs in self.graph.nodes(data=True):
            if attrs.get('node_type') == 'HASHTAG':
                text = attrs.get('hashtag_text', 'unknown')
                usage = attrs.get('usage_count', 0)
                hashtag_usage.append((text, usage))
        
        # Sort and take top N
        hashtag_usage.sort(key=lambda x: x[1], reverse=True)
        top_hashtags = hashtag_usage[:top_n]
        
        # Create bar chart
        fig, ax = plt.subplots(figsize=(15, 10))
        
        hashtags = [f"#{tag}" for tag, _ in top_hashtags]
        counts = [count for _, count in top_hashtags]
        
        bars = ax.barh(range(len(hashtags)), counts, 
                      color=plt.cm.viridis(np.linspace(0, 1, len(hashtags))))
        
        # Beautify
        ax.set_yticks(range(len(hashtags)))
        ax.set_yticklabels(hashtags, fontsize=10)
        ax.set_xlabel('Usage Count', fontsize=12, fontweight='bold')
        ax.set_title(f'🏷️ Top {top_n} Hashtags Usage', fontsize=16, fontweight='bold', pad=20)
        
        # Add value labels on bars
        for i, (bar, count) in enumerate(zip(bars, counts)):
            ax.text(count + max(counts) * 0.01, i, f'{count:,}', 
                   va='center', fontsize=9, fontweight='bold')
        
        ax.grid(axis='x', alpha=0.3)
        ax.set_facecolor('#1a1a1a')
        
        plt.tight_layout()
        plt.savefig('hashtag_usage_bar.png', dpi=300, bbox_inches='tight', 
                    facecolor='#1a1a1a', edgecolor='none')
        plt.show()
        
        return top_hashtags
    
    def create_cooccurrence_network(self, top_n=15):
        """Co-occurrence network görselleştirmesi"""
        print(f"🤝 Creating co-occurrence network (top {top_n} pairs)...")
        
        # Co-occurrence edge'lerini topla
        cooccur_edges = []
        for u, v, attrs in self.graph.edges(data=True):
            if attrs.get('relationship_type') == 'CO_OCCURS':
                weight = attrs.get('weight', 0)
                hashtag1 = self.graph.nodes[u].get('hashtag_text', 'unknown')
                hashtag2 = self.graph.nodes[v].get('hashtag_text', 'unknown')
                cooccur_edges.append((hashtag1, hashtag2, weight))
        
        # Sort by weight and take top N
        cooccur_edges.sort(key=lambda x: x[2], reverse=True)
        top_cooccur = cooccur_edges[:top_n]
        
        # Create network graph
        G = nx.Graph()
        for h1, h2, weight in top_cooccur:
            G.add_edge(h1, h2, weight=weight)
        
        # Layout
        pos = nx.spring_layout(G, k=3, iterations=50, seed=42)
        
        # Create figure
        fig, ax = plt.subplots(figsize=(15, 12))
        
        # Draw edges
        edges = G.edges(data=True)
        weights = [edge[2]['weight'] for edge in edges]
        max_weight = max(weights) if weights else 1
        
        for edge in edges:
            x1, y1 = pos[edge[0]]
            x2, y2 = pos[edge[1]]
            weight = edge[2]['weight']
            alpha = 0.3 + 0.7 * (weight / max_weight)
            width = 1 + 5 * (weight / max_weight)
            
            ax.plot([x1, x2], [y1, y2], color='#4ecdc4', 
                   alpha=alpha, linewidth=width, zorder=1)
        
        # Draw nodes
        node_sizes = []
        for node in G.nodes():
            degree = G.degree(node, weight='weight')
            size = 300 + degree / max_weight * 2000
            node_sizes.append(size)
        
        nx.draw_networkx_nodes(G, pos, node_size=node_sizes, 
                              node_color='#ff6b6b', alpha=0.8, ax=ax)
        
        # Draw labels
        labels = {node: f"#{node}" for node in G.nodes()}
        nx.draw_networkx_labels(G, pos, labels, font_size=9, 
                               font_color='white', font_weight='bold', ax=ax)
        
        ax.set_title('🤝 Hashtag Co-occurrence Network\n(Stronger connections = More co-occurrences)', 
                    fontsize=16, fontweight='bold', pad=20, color='white')
        ax.set_facecolor('#1a1a1a')
        ax.axis('off')
        
        plt.tight_layout()
        plt.savefig('cooccurrence_network.png', dpi=300, bbox_inches='tight', 
                    facecolor='#1a1a1a', edgecolor='none')
        plt.show()
        
        return top_cooccur
    
    def create_hashtag_wordcloud(self):
        """Hashtag word cloud"""
        print("☁️ Creating hashtag word cloud...")
        
        # Hashtag'leri ve usage count'larını topla
        hashtag_freq = {}
        for node, attrs in self.graph.nodes(data=True):
            if attrs.get('node_type') == 'HASHTAG':
                text = attrs.get('hashtag_text', '')
                usage = attrs.get('usage_count', 0)
                hashtag_freq[text] = usage
        
        # WordCloud oluştur
        if hashtag_freq:
            wordcloud = WordCloud(
                width=1200, height=800,
                background_color='#1a1a1a',
                colormap='viridis',
                max_words=100,
                relative_scaling=0.5,
                min_font_size=12
            ).generate_from_frequencies(hashtag_freq)
            
            fig, ax = plt.subplots(figsize=(15, 10))
            ax.imshow(wordcloud, interpolation='bilinear')
            ax.axis('off')
            ax.set_title('☁️ Hashtag Word Cloud\n(Size = Usage Frequency)', 
                        fontsize=16, fontweight='bold', pad=20, color='white')
            
            plt.tight_layout()
            plt.savefig('hashtag_wordcloud.png', dpi=300, bbox_inches='tight', 
                        facecolor='#1a1a1a', edgecolor='none')
            plt.show()
        else:
            print("❌ No hashtag data found for word cloud")
    
    def create_interactive_network_plotly(self):
        """Interactive network graph with Plotly"""
        print("🌐 Creating interactive network with Plotly...")
        
        # Sample network for demonstration (co-occurrence graph)
        cooccur_edges = []
        for u, v, attrs in self.graph.edges(data=True):
            if attrs.get('relationship_type') == 'CO_OCCURS':
                weight = attrs.get('weight', 0)
                if weight > 1000:  # Only strong connections
                    hashtag1 = self.graph.nodes[u].get('hashtag_text', 'unknown')
                    hashtag2 = self.graph.nodes[v].get('hashtag_text', 'unknown')
                    cooccur_edges.append((hashtag1, hashtag2, weight))
        
        # Create NetworkX graph
        G = nx.Graph()
        for h1, h2, weight in cooccur_edges[:50]:  # Limit for performance
            G.add_edge(h1, h2, weight=weight)
        
        # Layout
        pos = nx.spring_layout(G, k=2, iterations=50)
        
        # Prepare data for Plotly
        edge_x = []
        edge_y = []
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        node_x = []
        node_y = []
        node_text = []
        node_size = []
        
        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(f"#{node}")
            # Size based on degree
            degree = G.degree(node, weight='weight')
            node_size.append(10 + degree / 1000)  # Scale size
        
        # Create Plotly figure
        fig = go.Figure()
        
        # Add edges
        fig.add_trace(go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=1, color='rgba(78, 205, 196, 0.3)'),
            hoverinfo='none',
            mode='lines',
            name='Co-occurrences'
        ))
        
        # Add nodes
        fig.add_trace(go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text',
            marker=dict(
                size=node_size,
                color='#ff6b6b',
                line=dict(width=2, color='white')
            ),
            text=node_text,
            textposition="middle center",
            textfont=dict(size=10, color='white'),
            hoverinfo='text',
            name='Hashtags'
        ))
        
        # Layout
        fig.update_layout(
            title=dict(
                text='🕸️ Interactive Hashtag Co-occurrence Network',
                x=0.5,
                font=dict(size=20, color='white')
            ),
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=40),
            annotations=[
                dict(
                    text="Drag nodes to explore connections!",
                    showarrow=False,
                    xref="paper", yref="paper",
                    x=0.005, y=-0.002,
                    font=dict(color='white', size=12)
                )
            ],
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='#1a1a1a',
            paper_bgcolor='#1a1a1a'
        )
        
        # Save as HTML
        fig.write_html('interactive_network.html')
        fig.show()
        
        print("✅ Interactive network saved as 'interactive_network.html'")
    
    def create_engagement_analysis(self):
        """Engagement analizi"""
        print("📈 Creating engagement analysis...")
        
        # Tweet engagement'larını topla
        engagements = []
        for node, attrs in self.graph.nodes(data=True):
            if attrs.get('node_type') == 'TWEET':
                engagement = attrs.get('engagement_score', 0)
                if engagement > 0:
                    engagements.append(engagement)
        
        if not engagements:
            print("❌ No engagement data found")
            return
        
        # Create subplot
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('📈 Tweet Engagement Analysis', fontsize=16, fontweight='bold', color='white')
        
        # 1. Histogram
        ax1.hist(engagements, bins=50, color='#4ecdc4', alpha=0.7, edgecolor='white')
        ax1.set_xlabel('Engagement Score')
        ax1.set_ylabel('Frequency')
        ax1.set_title('Engagement Distribution')
        ax1.grid(alpha=0.3)
        
        # 2. Box plot
        ax2.boxplot(engagements, patch_artist=True, 
                   boxprops=dict(facecolor='#ff6b6b', alpha=0.7),
                   medianprops=dict(color='white', linewidth=2))
        ax2.set_ylabel('Engagement Score')
        ax2.set_title('Engagement Box Plot')
        ax2.grid(alpha=0.3)
        
        # 3. Top engagements
        top_engagements = sorted(engagements, reverse=True)[:20]
        ax3.bar(range(len(top_engagements)), top_engagements, color='#feca57', alpha=0.8)
        ax3.set_xlabel('Rank')
        ax3.set_ylabel('Engagement Score')
        ax3.set_title('Top 20 Engagements')
        ax3.grid(alpha=0.3)
        
        # 4. Cumulative distribution
        sorted_engagements = sorted(engagements)
        ax4.plot(sorted_engagements, np.linspace(0, 1, len(sorted_engagements)), 
                color='#9c27b0', linewidth=2)
        ax4.set_xlabel('Engagement Score')
        ax4.set_ylabel('Cumulative Probability')
        ax4.set_title('Cumulative Distribution')
        ax4.grid(alpha=0.3)
        
        # Stats
        stats_text = f"""
        📊 Engagement Stats:
        • Total Tweets: {len(engagements):,}
        • Mean: {np.mean(engagements):.1f}
        • Median: {np.median(engagements):.1f}
        • Max: {max(engagements):,}
        • 95th percentile: {np.percentile(engagements, 95):.1f}
        """
        
        fig.text(0.02, 0.02, stats_text, fontsize=10, color='white', 
                bbox=dict(boxstyle="round,pad=0.3", facecolor='rgba(255,255,255,0.1)'))
        
        plt.tight_layout()
        plt.savefig('engagement_analysis.png', dpi=300, bbox_inches='tight', 
                    facecolor='#1a1a1a', edgecolor='none')
        plt.show()
        
        return engagements
    
    def generate_all_visualizations(self):
        """Tüm görselleştirmeleri oluştur"""
        print("\n🎨 GENERATING ALL VISUALIZATIONS...")
        print("=" * 60)
        
        try:
            # 1. Topic Distribution
            topic_counts = self.create_topic_distribution_pie()
            
            # 2. Hashtag Usage
            top_hashtags = self.create_hashtag_usage_bar(20)
            
            # 3. Co-occurrence Network
            cooccur_data = self.create_cooccurrence_network(15)
            
            # 4. Word Cloud
            self.create_hashtag_wordcloud()
            
            # 5. Interactive Network
            self.create_interactive_network_plotly()
            
            # 6. Engagement Analysis
            engagement_data = self.create_engagement_analysis()
            
            print("\n✅ ALL VISUALIZATIONS COMPLETED!")
            print("📁 Generated files:")
            print("  • topic_distribution.png")
            print("  • hashtag_usage_bar.png") 
            print("  • cooccurrence_network.png")
            print("  • hashtag_wordcloud.png")
            print("  • interactive_network.html")
            print("  • engagement_analysis.png")
            
            return {
                'topic_counts': topic_counts,
                'top_hashtags': top_hashtags,
                'cooccurrences': cooccur_data,
                'engagements': engagement_data
            }
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None

# USAGE
if __name__ == "__main__":
    try:
        # Create visualizer
        viz = TwitterNetworkVisualizer("twitter_7day_mega_graph.pkl")
        
        # Generate all visualizations
        results = viz.generate_all_visualizations()
        
        if results:
            print(f"\n🎉 VISUALIZATION SUCCESS!")
            print("🖼️ Check the generated image files and interactive HTML!")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        
        # Fallback: Try individual visualizations
        print("\n🔄 Trying individual components...")
        try:
            viz = TwitterNetworkVisualizer("twitter_7day_mega_graph.pkl")
            viz.create_topic_distribution_pie()
        except Exception as e2:
            print(f"❌ Individual error: {str(e2)}")