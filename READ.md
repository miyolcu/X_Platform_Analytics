@'
# Twitter Network Analysis: 7-Day Multi-Domain Coordination Study

Advanced graph network analysis of 42.3 million tweets revealing sophisticated coordination patterns across multiple domains using high-performance computing.

## Project Overview

This repository contains a complete framework for analyzing coordinated behavior in large-scale Twitter networks. The analysis processes 7 consecutive days of Twitter data (October 19-25, 2023) revealing complex multi-domain influence operations spanning politics, entertainment, sports, and crisis response.

### Key Results

- **559,765 network nodes** and **762,766 edges** analyzed
- **7 super-active accounts** generating 350,000 tweets  
- **Multi-domain coordination** across 5 distinct content categories
- **59.9% hashtag density** (4x normal Twitter usage)
- **Processing time:** 4.1 minutes using 56-core parallel processing

## Quick Start

```python
from src.multi_database_graph_system import MultiDatabaseTwitterGraphSystem

# Initialize the analysis system
system = MultiDatabaseTwitterGraphSystem("path/to/databases")

# Build the mega graph
graph = system.build_mega_graph(tweet_limit_per_db=50000)

# Generate visualizations  
from src.network_visualizer import TwitterNetworkVisualizer
viz = TwitterNetworkVisualizer("data/twitter_7day_mega_graph.pkl")
viz.generate_all_visualizations()

├── src/                          # Core analysis scripts
│   ├── multi_database_graph_system.py    # Main graph system
│   ├── twitter_analyzer.py               # Initial data analysis
│   ├── advanced_network_queries.py       # Complex querying
│   ├── network_visualizer.py             # Visualization engine
│   └── detailed_graph_analysis.py        # Deep analysis tools
├── results/                      # Generated outputs
│   ├── visualizations/          # PNG charts and graphs
│   └── interactive_network.html # Interactive network explorer
├── data/                        # Processed data files
│   ├── twitter_7day_mega_graph.pkl      # Main network graph (91MB)
│   └── twitter_7day_mega_graph_metadata.json
├── docs/                        # Research documentation
└── requirements.txt            # Python dependencies