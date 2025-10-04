"""
Enhanced web content loader that can handle JavaScript-rendered content
"""
import asyncio
import time
import re
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright
from langchain_community.document_loaders import WebBaseLoader


class EnhancedWebLoader:
    """Enhanced web content loader with JavaScript support"""
    
    def __init__(self):
        pass
    
    def extract_content(self, url: str) -> Dict[str, Any]:
        """Extract content from URL, trying static loading first, then JavaScript rendering"""
        
        # First, try regular WebBaseLoader
        try:
            static_content = self._extract_with_webbaseloader(url)
            if self._is_content_sufficient(static_content['transcript']):
                return static_content
        except Exception as e:
            print(f"Static extraction failed: {e}")
        
        # If static content is insufficient, try JavaScript rendering
        print("Static content insufficient, trying JavaScript rendering...")
        return asyncio.run(self._extract_with_playwright(url))
    
    def _extract_with_webbaseloader(self, url: str) -> Dict[str, Any]:
        """Extract content using standard WebBaseLoader"""
        loader = WebBaseLoader(
            web_paths=[url],
            header_template={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        
        documents = loader.load()
        if not documents:
            raise Exception("No content could be extracted with WebBaseLoader")
        
        doc = documents[0]
        title = doc.metadata.get('title', 'Untitled')
        
        # Try to extract title from content if not in metadata
        if not title or title == 'Untitled':
            content_lines = doc.page_content.split('\n')
            for line in content_lines[:10]:
                line = line.strip()
                if line and len(line) < 200:
                    title = line
                    break
        
        text = doc.page_content.strip()
        lines = (line.strip() for line in text.splitlines())
        text = '\n'.join(line for line in lines if line)
        
        return {
            'content_type': 'website',
            'title': title,
            'description': f'Website content from {url}',
            'transcript': text,
            'metadata': {
                'url': url,
                'content_length': len(text),
                'extraction_method': 'static',
                'source': doc.metadata.get('source', url),
                'language': doc.metadata.get('language', 'unknown')
            }
        }
    
    async def _extract_with_playwright(self, url: str) -> Dict[str, Any]:
        """Extract content using Playwright for JavaScript-rendered content"""
        async with async_playwright() as p:
            try:
                # Launch browser
                browser = await p.chromium.launch(
                    headless=True,
                    args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu']
                )
                
                # Create page
                page = await browser.new_page(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
                )
                
                # Navigate to page
                await page.goto(url, wait_until='networkidle', timeout=30000)
                
                # Wait a bit more for dynamic content
                await page.wait_for_timeout(3000)
                
                # Extract title
                title = "Untitled"
                try:
                    title = await page.title()
                    if not title:
                        # Try h1 tags
                        h1_element = await page.query_selector('h1')
                        if h1_element:
                            title = await h1_element.inner_text()
                except:
                    pass
                
                # Extract main content
                content_text = ""
                
                # Try different content selectors in order of preference
                # Enhanced for company websites
                content_selectors = [
                    "article",
                    ".content", 
                    ".post-content",
                    ".blog-content", 
                    ".article-content",
                    "main",
                    ".main-content",
                    "#content",
                    ".entry-content",
                    # Company-specific selectors
                    ".about-section",
                    ".company-info",
                    ".hero-section",
                    ".intro",
                    ".description",
                    "section[class*='about']",
                    "div[class*='about']",
                    "section[class*='company']",
                    "div[class*='company']"
                ]
                
                for selector in content_selectors:
                    try:
                        elements = await page.query_selector_all(selector)
                        if elements:
                            texts = []
                            for element in elements:
                                text = await element.inner_text()
                                if text and text.strip():
                                    texts.append(text.strip())
                            if texts:
                                content_text = '\n\n'.join(texts)
                                break
                    except:
                        continue
                
                # If no specific content containers found, extract structured company data
                if not content_text:
                    content_text = await self._extract_company_content(page)
                
                # If still no content, get body text as fallback
                if not content_text:
                    try:
                        body_element = await page.query_selector('body')
                        if body_element:
                            content_text = await body_element.inner_text()
                    except:
                        # Last resort: get all text content
                        content_text = await page.inner_text('body')
                
                # Clean and process the extracted text
                content_text = self._clean_extracted_text(content_text)
                
                await browser.close()
                
                return {
                    'content_type': 'website',
                    'title': title,
                    'description': f'JavaScript-rendered website content from {url}',
                    'transcript': content_text,
                    'metadata': {
                        'url': url,
                        'content_length': len(content_text),
                        'extraction_method': 'playwright',
                        'page_title': title
                    }
                }
                
            except Exception as e:
                raise Exception(f"Error extracting content with Playwright: {str(e)}")
    
    def _is_content_sufficient(self, content: str) -> bool:
        """Determine if the extracted content is sufficient (not just navigation/footer)"""
        if not content:
            return False
        
        content = content.strip()
        
        # Too short content is likely just navigation
        if len(content) < 500:
            return False
        
        # Check for signs of substantial content vs just navigation/footer
        # Count meaningful words (more than 3 characters)
        words = [word for word in content.split() if len(word) > 3]
        
        if len(words) < 50:  # Less than 50 meaningful words suggests just navigation
            return False
        
        # Look for common navigation/footer-only indicators
        navigation_indicators = [
            'contact us', 'follow us', 'sign up', 'solutions', 'industries',
            'privacy policy', 'terms of service', 'copyright', '©'
        ]
        
        content_lower = content.lower()
        nav_indicator_count = sum(1 for indicator in navigation_indicators if indicator in content_lower)
        
        # If most of the content is navigation indicators, it's not sufficient
        if nav_indicator_count > 5 and len(words) < 200:
            return False
        
        return True
    
    async def _extract_company_content(self, page) -> str:
        """Extract company-specific content like about info, services, contact details"""
        content_parts = []
        
        # Extract hero/banner text
        hero_selectors = [
            ".hero h1, .banner h1, .header h1",
            ".hero p, .banner p, .header p",
            ".hero-content, .banner-content"
        ]
        
        for selector in hero_selectors:
            try:
                elements = await page.query_selector_all(selector)
                for element in elements:
                    text = await element.inner_text()
                    if text and text.strip() and len(text.strip()) > 10:
                        content_parts.append(text.strip())
            except:
                continue
        
        # Extract about/company information
        about_selectors = [
            "section:has-text('About'), div:has-text('About')",
            "section:has-text('Company'), div:has-text('Company')", 
            "section:has-text('Our Story'), div:has-text('Our Story')",
            "section:has-text('Mission'), div:has-text('Mission')",
            "section:has-text('Vision'), div:has-text('Vision')"
        ]
        
        for selector in about_selectors:
            try:
                elements = await page.query_selector_all(selector)
                for element in elements:
                    text = await element.inner_text()
                    if text and text.strip() and len(text.strip()) > 50:
                        content_parts.append(text.strip())
            except:
                continue
        
        # Extract services/products information
        services_selectors = [
            "section:has-text('Services'), div:has-text('Services')",
            "section:has-text('Products'), div:has-text('Products')",
            "section:has-text('Solutions'), div:has-text('Solutions')",
            "section:has-text('What we do'), div:has-text('What we do')"
        ]
        
        for selector in services_selectors:
            try:
                elements = await page.query_selector_all(selector)
                for element in elements:
                    text = await element.inner_text()
                    if text and text.strip() and len(text.strip()) > 50:
                        content_parts.append(text.strip())
            except:
                continue
        
        # Extract contact information
        contact_selectors = [
            "section:has-text('Contact'), div:has-text('Contact')",
            "footer",
            ".contact-info, .contact-details"
        ]
        
        for selector in contact_selectors:
            try:
                elements = await page.query_selector_all(selector)
                for element in elements:
                    text = await element.inner_text()
                    if text and text.strip() and len(text.strip()) > 20:
                        # Filter contact info to relevant parts
                        lines = text.split('\n')
                        relevant_lines = []
                        for line in lines:
                            line = line.strip()
                            # Include lines with email, phone, address patterns
                            if any(pattern in line.lower() for pattern in ['email', 'phone', 'tel:', 'address', '@', '+1', '(']):
                                relevant_lines.append(line)
                        if relevant_lines:
                            content_parts.append('\n'.join(relevant_lines))
            except:
                continue
        
        return '\n\n'.join(content_parts) if content_parts else ""
    
    def _clean_extracted_text(self, text: str) -> str:
        """Clean and format extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace and empty lines
        lines = [line.strip() for line in text.splitlines()]
        lines = [line for line in lines if line]
        
        # Join with proper spacing
        cleaned_text = '\n'.join(lines)
        
        # Remove duplicate consecutive lines
        lines = cleaned_text.split('\n')
        deduplicated_lines = []
        prev_line = ""
        
        for line in lines:
            if line != prev_line:
                deduplicated_lines.append(line)
            prev_line = line
        
        return '\n'.join(deduplicated_lines)
    
    def __del__(self):
        """Cleanup driver if it exists"""
        if hasattr(self, 'driver') and self.driver:
            try:
                self.driver.quit()
            except:
                pass