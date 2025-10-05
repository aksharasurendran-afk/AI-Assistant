import os
import json
import httpx
import logging
from typing import Dict, Any, List
from urllib.parse import urlparse, parse_qs

logger = logging.getLogger(__name__)

class DatabaseChatService:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY", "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")
        self.groq_base_url = "https://api.groq.com/openai/v1"
    
    async def generate_sql_query(self, user_message: str, schema_info: str, database_type: str) -> str:
        """Generate SQL query using Groq API"""
        
        # Prepare the prompt
        prompt = f"""
You are a SQL expert assistant. Your task is to convert natural language questions into SQL queries.

Database Type: {database_type}

{schema_info}

User Question: {user_message}

Generate a SQL query that answers the user's question. Follow these guidelines:
1. Only return the SQL query, no explanations or additional text
2. Use proper {database_type} syntax
3. Be careful with column names and table names
4. Use appropriate WHERE clauses for filtering
5. Limit results to reasonable amounts (use LIMIT clause)
6. For safety, avoid any DDL operations (CREATE, ALTER, DROP)
7. Only use SELECT queries

SQL Query:
"""
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.groq_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.groq_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "llama-3.1-8b-instant",
                        "messages": [
                            {"role": "system", "content": "You are a SQL expert. Convert natural language to SQL queries."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.1,
                        "max_tokens": 500
                    }
                )
                
                if response.status_code != 200:
                    raise Exception(f"Groq API error: {response.text}")
                
                result = response.json()
                sql_query = result["choices"][0]["message"]["content"].strip()
                
                # Clean up the SQL query (remove any markdown formatting)
                if sql_query.startswith("```"):
                    lines = sql_query.split("\n")
                    sql_query = "\n".join(lines[1:-1])  # Remove first and last line (``` markers)
                
                # Remove any remaining backticks or extra formatting
                sql_query = sql_query.replace("`", "").strip()
                
                return sql_query
                
        except Exception as e:
            logger.error(f"Error generating SQL query with Groq: {str(e)}")
            raise Exception(f"Failed to generate SQL query: {str(e)}")
    
    async def generate_query_response(self, user_message: str, sql_query: str, query_result: List[Dict[str, Any]]) -> str:
        """Generate a natural language response based on the query results using Groq"""
        
        # Prepare the results for the prompt
        if len(query_result) == 0:
            result_text = "No results found."
        elif len(query_result) > 10:
            result_text = f"Found {len(query_result)} results. Here are the first 10:\n"
            result_text += json.dumps(query_result[:10], indent=2)
            result_text += f"\n\n(Showing 10 of {len(query_result)} total results)"
        else:
            result_text = f"Found {len(query_result)} results:\n"
            result_text += json.dumps(query_result, indent=2)
        
        prompt = f"""
User asked: {user_message}

The SQL query executed was:
{sql_query}

Results:
{result_text}

Provide a clear, natural language response to the user's question based on these results. Be concise but informative. If there are many results, summarize the key findings. If no results were found, explain that appropriately.
"""
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.groq_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.groq_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "llama-3.1-8b-instant",
                        "messages": [
                            {"role": "system", "content": "You are a helpful assistant that explains database query results in natural language."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 800
                    }
                )
                
                if response.status_code != 200:
                    raise Exception(f"Groq API error: {response.text}")
                
                result = response.json()
                ai_response = result["choices"][0]["message"]["content"].strip()
                
                return ai_response
                
        except Exception as e:
            logger.error(f"Error generating query response with Groq: {str(e)}")
            raise Exception(f"Failed to generate query response: {str(e)}")
    
    async def get_database_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get the database schema information"""
        try:
            if connection_data["database_type"] == "postgresql":
                return await self.get_postgresql_schema(connection_data)
            elif connection_data["database_type"] == "mysql":
                return await self.get_mysql_schema(connection_data)
            elif connection_data["database_type"] == "sqlite":
                return await self.get_sqlite_schema(connection_data)
            else:
                raise ValueError(f"Unsupported database type: {connection_data['database_type']}")
        except Exception as e:
            logger.error(f"Error getting database schema: {str(e)}")
            return "Schema information unavailable"
    
    async def get_postgresql_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get PostgreSQL schema information"""
        import psycopg2
        
        # Use original URL if available, otherwise build connection string
        if "original_url" in connection_data:
            conn = psycopg2.connect(connection_data["original_url"])
        else:
            conn_str = f"postgresql://{connection_data['username']}:{connection_data['password']}@{connection_data['host']}:{connection_data['port']}/{connection_data['database_name']}"
            conn = psycopg2.connect(conn_str)
        
        try:
            cursor = conn.cursor()
            
            # Get tables and their columns
            cursor.execute("""
                SELECT 
                    table_name, 
                    column_name, 
                    data_type, 
                    is_nullable,
                    column_default
                FROM information_schema.columns 
                WHERE table_schema = 'public'
                ORDER BY table_name, ordinal_position;
            """)
            
            schema_info = {}
            for table_name, column_name, data_type, is_nullable, column_default in cursor.fetchall():
                if table_name not in schema_info:
                    schema_info[table_name] = []
                schema_info[table_name].append({
                    "column": column_name,
                    "type": data_type,
                    "nullable": is_nullable == "YES",
                    "default": column_default
                })
            
            # Format schema as text
            schema_text = "Database Schema:\n\n"
            for table_name, columns in schema_info.items():
                schema_text += f"Table: {table_name}\n"
                for col in columns:
                    nullable = "NULL" if col["nullable"] else "NOT NULL"
                    default = f" DEFAULT {col['default']}" if col["default"] else ""
                    schema_text += f"  - {col['column']}: {col['type']} {nullable}{default}\n"
                schema_text += "\n"
            
            return schema_text
        
        finally:
            conn.close()
    
    async def get_mysql_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get MySQL schema information"""
        import pymysql
        
        conn = pymysql.connect(
            host=connection_data['host'],
            port=connection_data['port'],
            user=connection_data['username'],
            password=connection_data['password'],
            database=connection_data['database_name']
        )
        
        try:
            cursor = conn.cursor()
            
            # Get tables and their columns
            cursor.execute("""
                SELECT 
                    table_name, 
                    column_name, 
                    data_type, 
                    is_nullable,
                    column_default
                FROM information_schema.columns 
                WHERE table_schema = %s
                ORDER BY table_name, ordinal_position;
            """, (connection_data['database_name'],))
            
            schema_info = {}
            for table_name, column_name, data_type, is_nullable, column_default in cursor.fetchall():
                if table_name not in schema_info:
                    schema_info[table_name] = []
                schema_info[table_name].append({
                    "column": column_name,
                    "type": data_type,
                    "nullable": is_nullable == "YES",
                    "default": column_default
                })
            
            # Format schema as text
            schema_text = "Database Schema:\n\n"
            for table_name, columns in schema_info.items():
                schema_text += f"Table: {table_name}\n"
                for col in columns:
                    nullable = "NULL" if col["nullable"] else "NOT NULL"
                    default = f" DEFAULT {col['default']}" if col["default"] else ""
                    schema_text += f"  - {col['column']}: {col['type']} {nullable}{default}\n"
                schema_text += "\n"
            
            return schema_text
        
        finally:
            conn.close()
    
    async def get_sqlite_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get SQLite schema information"""
        import sqlite3
        
        conn = sqlite3.connect(connection_data['database_name'])
        
        try:
            cursor = conn.cursor()
            
            # Get all table names
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            
            schema_text = "Database Schema:\n\n"
            
            for (table_name,) in tables:
                # Get table info
                cursor.execute(f"PRAGMA table_info({table_name});")
                columns = cursor.fetchall()
                
                schema_text += f"Table: {table_name}\n"
                for cid, name, type_, notnull, default_value, pk in columns:
                    nullable = "NOT NULL" if notnull else "NULL"
                    default = f" DEFAULT {default_value}" if default_value else ""
                    primary = " PRIMARY KEY" if pk else ""
                    schema_text += f"  - {name}: {type_} {nullable}{default}{primary}\n"
                schema_text += "\n"
            
            return schema_text
        
        finally:
            conn.close()
    
    async def execute_database_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute SQL query on the database"""
        
        # Security check: only allow SELECT queries
        sql_upper = sql_query.upper().strip()
        if not sql_upper.startswith("SELECT"):
            raise ValueError("Only SELECT queries are allowed for security reasons")
        
        # Check for dangerous keywords
        dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
        for keyword in dangerous_keywords:
            if keyword in sql_upper:
                raise ValueError(f"Query contains dangerous keyword: {keyword}")
        
        if connection_data["database_type"] == "postgresql":
            return await self.execute_postgresql_query(connection_data, sql_query)
        elif connection_data["database_type"] == "mysql":
            return await self.execute_mysql_query(connection_data, sql_query)
        elif connection_data["database_type"] == "sqlite":
            return await self.execute_sqlite_query(connection_data, sql_query)
        else:
            raise ValueError(f"Unsupported database type: {connection_data['database_type']}")
    
    async def execute_postgresql_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute PostgreSQL query"""
        import psycopg2
        
        # Use original URL if available, otherwise build connection string
        if "original_url" in connection_data:
            conn = psycopg2.connect(connection_data["original_url"])
        else:
            conn_str = f"postgresql://{connection_data['username']}:{connection_data['password']}@{connection_data['host']}:{connection_data['port']}/{connection_data['database_name']}"
            conn = psycopg2.connect(conn_str)
        
        try:
            # Try to use RealDictCursor if available, otherwise use regular cursor
            try:
                import psycopg2.extras
                cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                cursor.execute(sql_query)
                results = cursor.fetchall()
                return [dict(row) for row in results]
            except (ImportError, AttributeError):
                # Fallback to regular cursor
                cursor = conn.cursor()
                cursor.execute(sql_query)
                columns = [desc[0] for desc in cursor.description]
                results = cursor.fetchall()
                return [dict(zip(columns, row)) for row in results]
        
        finally:
            conn.close()
    
    async def execute_mysql_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute MySQL query"""
        import pymysql.cursors
        
        conn = pymysql.connect(
            host=connection_data['host'],
            port=connection_data['port'],
            user=connection_data['username'],
            password=connection_data['password'],
            database=connection_data['database_name'],
            cursorclass=pymysql.cursors.DictCursor
        )
        
        try:
            cursor = conn.cursor()
            cursor.execute(sql_query)
            
            results = cursor.fetchall()
            return results
        
        finally:
            conn.close()
    
    async def execute_sqlite_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute SQLite query"""
        import sqlite3
        
        conn = sqlite3.connect(connection_data['database_name'])
        conn.row_factory = sqlite3.Row  # This allows us to access columns by name
        
        try:
            cursor = conn.cursor()
            cursor.execute(sql_query)
            
            results = cursor.fetchall()
            return [dict(row) for row in results]
        
        finally:
            conn.close()
