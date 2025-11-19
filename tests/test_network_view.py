"""Tests for network visualization module.

This module tests the conversion of NetworkX graphs to Cytoscape format,
visual encoding, stylesheet generation, and layout management.
"""

import pytest
import networkx as nx
import numpy as np

from src.visualization.network_view import (
    graph_to_cytoscape_elements,
    apply_visual_encoding,
    generate_stylesheet,
    compute_layout,
    cache_layout,
    initialize_from_previous,
    progressive_render,
    apply_level_of_detail,
    simplify_labels,
)


class TestGraphToCytoscapeElements:
    """Test graph to Cytoscape conversion."""
    
    def test_basic_conversion(self):
        """Test basic graph conversion."""
        G = nx.Graph()
        G.add_node("A", sector="Tech", market_cap=1000.0)
        G.add_node("B", sector="Finance", market_cap=2000.0)
        G.add_edge("A", "B", correlation=0.7)
        
        elements = graph_to_cytoscape_elements(G)
        
        assert len(elements) == 3  # 2 nodes + 1 edge
        assert any(e["data"]["id"] == "A" for e in elements)
        assert any(e["data"]["id"] == "B" for e in elements)
        assert any("source" in e["data"] and e["data"]["source"] == "A" for e in elements)
    
    def test_node_attributes_preserved(self):
        """Test that node attributes are preserved."""
        G = nx.Graph()
        G.add_node("AAPL", sector="Technology", market_cap=2500.0, community=1)
        
        elements = graph_to_cytoscape_elements(G)
        
        node_element = next(e for e in elements if e["data"]["id"] == "AAPL")
        assert node_element["data"]["sector"] == "Technology"
        assert node_element["data"]["market_cap"] == 2500.0
        assert node_element["data"]["community"] == 1
    
    def test_edge_attributes_preserved(self):
        """Test that edge attributes are preserved."""
        G = nx.Graph()
        G.add_edge("A", "B", correlation=0.85, weight=0.15)
        
        elements = graph_to_cytoscape_elements(G)
        
        edge_element = next(e for e in elements if "source" in e["data"])
        assert edge_element["data"]["correlation"] == 0.85
        assert edge_element["data"]["weight"] == 0.15
    
    def test_empty_graph_raises_error(self):
        """Test that empty graph raises ValueError."""
        G = nx.Graph()
        
        with pytest.raises(ValueError, match="at least one node"):
            graph_to_cytoscape_elements(G)
    
    def test_large_graph_warning(self):
        """Test that large graphs trigger warning."""
        G = nx.complete_graph(1001)  # > 1000 nodes
        
        with pytest.warns(UserWarning, match="1001 nodes"):
            graph_to_cytoscape_elements(G)
    
    def test_numpy_type_conversion(self):
        """Test that numpy types are converted to Python types."""
        G = nx.Graph()
        G.add_node("A", value=np.int64(42), float_val=np.float64(3.14))
        
        elements = graph_to_cytoscape_elements(G)
        
        node_element = next(e for e in elements if e["data"]["id"] == "A")
        assert isinstance(node_element["data"]["value"], int)
        assert isinstance(node_element["data"]["float_val"], float)


class TestApplyVisualEncoding:
    """Test visual encoding application."""
    
    def test_node_size_computation(self):
        """Test node size computation from graph."""
        G = nx.Graph()
        G.add_node("A", market_cap=1000.0)
        G.add_node("B", market_cap=2000.0)
        G.add_node("C", market_cap=3000.0)
        
        elements = graph_to_cytoscape_elements(G)
        encoding_params = {
            "node_size": "market_cap",
            "node_size_range": [10, 50],
        }
        
        updated = apply_visual_encoding(elements, encoding_params, G)
        
        nodes = [e for e in updated if "source" not in e.get("data", {})]
        sizes = [n["data"].get("size") for n in nodes if "size" in n["data"]]
        
        assert len(sizes) == 3
        assert all(10 <= s <= 50 for s in sizes)
    
    def test_edge_width_computation(self):
        """Test edge width computation from correlation."""
        G = nx.Graph()
        G.add_edge("A", "B", correlation=0.8)
        G.add_edge("A", "C", correlation=0.3)
        
        elements = graph_to_cytoscape_elements(G)
        encoding_params = {
            "edge_width_scale": 5.0,
        }
        
        updated = apply_visual_encoding(elements, encoding_params, G)
        
        edges = [e for e in updated if "source" in e.get("data", {})]
        widths = [e["data"].get("width") for e in edges if "width" in e["data"]]
        
        assert len(widths) == 2
        assert widths[0] > widths[1]  # Stronger correlation = wider edge


class TestGenerateStylesheet:
    """Test stylesheet generation."""
    
    def test_basic_stylesheet(self):
        """Test basic stylesheet generation."""
        encoding_params = {
            "node_color": "community",
            "node_size": "market_cap",
            "edge_color": "correlation_sign",
            "colors": {
                "positive_correlation": "#2E86AB",
                "negative_correlation": "#A23B72",
                "node_default": "#C8C8C8",
            }
        }
        
        stylesheet = generate_stylesheet(encoding_params)
        
        assert isinstance(stylesheet, list)
        assert len(stylesheet) > 0
        
        # Check for node and edge base styles
        selectors = [s["selector"] for s in stylesheet]
        assert "node" in selectors
        assert "edge" in selectors
    
    def test_edge_color_styles(self):
        """Test edge color stylesheet rules."""
        encoding_params = {
            "edge_color": "correlation_sign",
            "colors": {
                "positive_correlation": "#2E86AB",
                "negative_correlation": "#A23B72",
            }
        }
        
        stylesheet = generate_stylesheet(encoding_params)
        
        selectors = [s["selector"] for s in stylesheet]
        assert ".edge-positive" in selectors
        assert ".edge-negative" in selectors
    
    def test_hover_styles(self):
        """Test hover stylesheet rules."""
        encoding_params = {}
        stylesheet = generate_stylesheet(encoding_params)
        
        selectors = [s["selector"] for s in stylesheet]
        assert "node:hover" in selectors
        assert "edge:hover" in selectors


class TestLayoutManagement:
    """Test layout computation and caching."""
    
    def test_compute_layout_cose(self):
        """Test cose layout computation."""
        G = nx.Graph()
        G.add_edge("A", "B")
        
        layout = compute_layout(G, algorithm="cose")
        
        assert layout["name"] == "cose"
        assert "gravity" in layout
        assert "edgeElasticity" in layout
    
    def test_compute_layout_circle(self):
        """Test circle layout computation."""
        G = nx.Graph()
        G.add_edge("A", "B")
        
        layout = compute_layout(G, algorithm="circle")
        
        assert layout["name"] == "circle"
    
    def test_compute_layout_custom_params(self):
        """Test layout with custom parameters."""
        G = nx.Graph()
        layout_params = {
            "gravity": 2,
            "edge_elasticity": 200,
        }
        
        layout = compute_layout(G, algorithm="cose", layout_params=layout_params)
        
        assert layout["gravity"] == 2
        assert layout["edgeElasticity"] == 200
    
    def test_cache_layout(self):
        """Test layout caching."""
        elements = [
            {"data": {"id": "A", "position": {"x": 100, "y": 200}}},
            {"data": {"id": "B", "position": {"x": 300, "y": 400}}},
        ]
        
        cache_storage = {}
        cache_layout(elements, timestamp="2020-01-01", cache_storage=cache_storage)
        
        assert "2020-01-01" in cache_storage
        assert len(cache_storage["2020-01-01"]) == 2
    
    def test_initialize_from_previous(self):
        """Test initializing positions from cache."""
        # Cache some positions
        cache_storage = {
            "2020-01-01": {
                "A": {"x": 100, "y": 200},
                "B": {"x": 300, "y": 400},
            }
        }
        
        elements = [
            {"data": {"id": "A"}},
            {"data": {"id": "B"}},
        ]
        
        updated = initialize_from_previous(elements, "2020-01-01", cache_storage)
        
        assert updated[0]["data"]["position"] == {"x": 100, "y": 200}
        assert updated[1]["data"]["position"] == {"x": 300, "y": 400}


class TestPerformanceOptimizations:
    """Test performance optimization functions."""
    
    def test_progressive_render(self):
        """Test progressive rendering split."""
        elements = [
            {"data": {"id": "A"}},
            {"data": {"id": "B"}},
            {"data": {"source": "A", "target": "B"}},
        ]
        
        initial, remaining = progressive_render(elements, render_nodes_first=True)
        
        assert len(initial) == 2  # Nodes
        assert len(remaining) == 1  # Edges
    
    def test_apply_level_of_detail(self):
        """Test level-of-detail filtering."""
        elements = [
            {"data": {"id": "A"}},
            {"data": {"id": "B"}},
            {"data": {"source": "A", "target": "B", "correlation": 0.8}},
            {"data": {"source": "A", "target": "B", "correlation": 0.2}},
        ]
        
        # Zoomed out - should filter weak edges
        filtered = apply_level_of_detail(elements, zoom_level=0.5, min_edge_threshold=0.3)
        
        # Should keep nodes and strong edge, filter weak edge
        assert len(filtered) == 3  # 2 nodes + 1 strong edge
    
    def test_simplify_labels(self):
        """Test label simplification."""
        elements = [
            {"data": {"id": "A", "label": "Apple Inc."}},
            {"data": {"id": "B", "label": "Microsoft Corp."}},
        ]
        
        # Zoomed out - should hide labels
        simplified = simplify_labels(elements, zoom_level=0.3, min_zoom_for_labels=0.5)
        
        assert simplified[0]["data"]["label"] == ""
        assert "_original_label" in simplified[0]["data"]


class TestIntegration:
    """Integration tests for full workflow."""
    
    def test_full_workflow(self):
        """Test complete workflow from graph to styled elements."""
        # Create graph
        G = nx.Graph()
        G.add_node("AAPL", sector="Technology", market_cap=2500.0, community=1)
        G.add_node("MSFT", sector="Technology", market_cap=2000.0, community=1)
        G.add_edge("AAPL", "MSFT", correlation=0.75)
        
        # Convert to Cytoscape
        elements = graph_to_cytoscape_elements(G)
        
        # Apply visual encoding
        encoding_params = {
            "node_color": "sector",
            "node_size": "market_cap",
            "edge_color": "correlation_sign",
            "node_size_range": [10, 50],
            "edge_width_scale": 5.0,
        }
        encoded = apply_visual_encoding(elements, encoding_params, G)
        
        # Generate stylesheet
        stylesheet = generate_stylesheet(encoding_params)
        
        # Verify results
        assert len(encoded) == 3  # 2 nodes + 1 edge
        assert len(stylesheet) > 0
        
        # Check that nodes have size data
        nodes = [e for e in encoded if "source" not in e.get("data", {})]
        assert all("size" in n["data"] for n in nodes)
        
        # Check that edges have width data
        edges = [e for e in encoded if "source" in e.get("data", {})]
        assert all("width" in e["data"] for e in edges)

