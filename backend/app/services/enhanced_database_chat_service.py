import os
import json
import httpx
import logging
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse, parse_qs
import sqlite3

logger = logging.getLogger(__name__)

class EnhancedDatabaseChatService:
    """
    Enhanced Database Chat Service following LangChain Q&A system pattern:
    1. Convert question to SQL query
    2. Execute SQL query  
    3. Answer the question using query results
    """
    
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY", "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")
        self.groq_base_url = "https://api.groq.com/openai/v1"
    
    async def process_database_query(self, connection_data: Dict[str, Any], user_message: str, database_type: str) -> Dict[str, Any]:
        """
        Main method that follows the Q&A system pattern:
        1. Convert question to SQL query
        2. Execute SQL query
        3. Answer the question
        """
        try:
            # Step 1: Convert question to SQL query
            sql_query = await self._convert_question_to_sql(user_message, connection_data, database_type)
            
            # Step 2: Execute SQL query
            query_result = await self._execute_sql_query(connection_data, sql_query, database_type)
            
            # Step 3: Answer the question using query results
            answer = await self._generate_answer(user_message, sql_query, query_result)
            
            return {
                "sql_query": sql_query,
                "query_result": query_result,
                "answer": answer,
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error in database query processing: {str(e)}")
            return {
                "error": str(e),
                "success": False
            }
    
    async def _convert_question_to_sql(self, user_message: str, connection_data: Dict[str, Any], database_type: str) -> str:
        """Convert natural language question to SQL query"""
        
        # Get schema information
        schema_info = await self._get_database_schema(connection_data, database_type)
        
        # Prepare the prompt following LangChain pattern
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
5. Limit results to reasonable amounts (use LIMIT clause when appropriate)
6. For safety, avoid any DDL operations (CREATE, ALTER, DROP)
7. Only use SELECT queries
8. Pay attention to use only the column names that you can see in the schema description
9. Be careful to not query for columns that do not exist
10. Only query for the relevant columns given the question

SQL Query:
"""
        
        try:
            # Use Groq API for SQL generation
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.groq_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.groq_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "llama-3.1-8b-instant",
                        "messages": [
                            {"role": "system", "content": "You are a SQL expert. Convert natural language to SQL queries. Only return the SQL query, no explanations."},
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
                
                # Clean up the SQL query
                sql_query = self._clean_sql_query(sql_query)
                
                return sql_query
                
        except Exception as e:
            logger.error(f"Error generating SQL query: {str(e)}")
            raise Exception(f"Failed to generate SQL query: {str(e)}")
    
    async def _execute_sql_query(self, connection_data: Dict[str, Any], sql_query: str, database_type: str) -> List[Dict[str, Any]]:
        """Execute SQL query and return results"""
        
        if database_type.lower() == 'postgresql':
            return await self._execute_postgresql_query(connection_data, sql_query)
        elif database_type.lower() == 'mysql':
            return await self._execute_mysql_query(connection_data, sql_query)
        elif database_type.lower() == 'sqlite':
            return await self._execute_sqlite_query(connection_data, sql_query)
        else:
            raise Exception(f"Unsupported database type: {database_type}")
    
    async def _execute_postgresql_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute PostgreSQL query with proper error handling"""
        try:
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
                
        except Exception as e:
            logger.error(f"Error executing PostgreSQL query: {str(e)}")
            raise Exception(f"Failed to execute PostgreSQL query: {str(e)}")
    
    async def _execute_mysql_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute MySQL query"""
        try:
            import pymysql
            
            conn = pymysql.connect(
                host=connection_data['host'],
                port=connection_data['port'],
                user=connection_data['username'],
                password=connection_data['password'],
                database=connection_data['database_name']
            )
            
            try:
                cursor = conn.cursor(pymysql.cursors.DictCursor)
                cursor.execute(sql_query)
                results = cursor.fetchall()
                return [dict(row) for row in results]
            
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Error executing MySQL query: {str(e)}")
            raise Exception(f"Failed to execute MySQL query: {str(e)}")
    
    async def _execute_sqlite_query(self, connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
        """Execute SQLite query"""
        try:
            # Use original URL if available, otherwise build path
            if "original_url" in connection_data:
                # Parse SQLite URL
                parsed_url = urlparse(connection_data["original_url"])
                db_path = parsed_url.path
            else:
                db_path = connection_data.get('database_name', 'database.db')
            
            # Handle relative paths
            if not db_path.startswith('/'):
                db_path = f"/app/{db_path}"
            
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row  # This allows dict-like access
            
            try:
                cursor = conn.cursor()
                cursor.execute(sql_query)
                results = cursor.fetchall()
                return [dict(row) for row in results]
            
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Error executing SQLite query: {str(e)}")
            raise Exception(f"Failed to execute SQLite query: {str(e)}")
    
    async def _get_database_schema(self, connection_data: Dict[str, Any], database_type: str) -> str:
        """Get database schema information"""
        
        if database_type.lower() == 'postgresql':
            return await self._get_postgresql_schema(connection_data)
        elif database_type.lower() == 'mysql':
            return await self._get_mysql_schema(connection_data)
        elif database_type.lower() == 'sqlite':
            return await self._get_sqlite_schema(connection_data)
        else:
            return "Schema information not available for this database type."
    
    async def _get_postgresql_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get PostgreSQL schema information"""
        try:
            import psycopg2
            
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
                
                return self._format_schema(schema_info)
            
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Error getting PostgreSQL schema: {str(e)}")
            return f"Error retrieving schema: {str(e)}"
    
    async def _get_mysql_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get MySQL schema information"""
        try:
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
                
                return self._format_schema(schema_info)
            
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Error getting MySQL schema: {str(e)}")
            return f"Error retrieving schema: {str(e)}"
    
    async def _get_sqlite_schema(self, connection_data: Dict[str, Any]) -> str:
        """Get SQLite schema information"""
        try:
            # Use original URL if available, otherwise build path
            if "original_url" in connection_data:
                parsed_url = urlparse(connection_data["original_url"])
                db_path = parsed_url.path
            else:
                db_path = connection_data.get('database_name', 'database.db')
            
            # Handle relative paths
            if not db_path.startswith('/'):
                db_path = f"/app/{db_path}"
            
            conn = sqlite3.connect(db_path)
            
            try:
                cursor = conn.cursor()
                
                # Get all tables
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = cursor.fetchall()
                
                schema_info = {}
                for (table_name,) in tables:
                    cursor.execute(f"PRAGMA table_info({table_name});")
                    columns = cursor.fetchall()
                    
                    schema_info[table_name] = []
                    for col in columns:
                        schema_info[table_name].append({
                            "column": col[1],  # column name
                            "type": col[2],    # data type
                            "nullable": col[3] == 0,  # not null flag
                            "default": col[4]  # default value
                        })
                
                return self._format_schema(schema_info)
            
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Error getting SQLite schema: {str(e)}")
            return f"Error retrieving schema: {str(e)}"
    
    def _format_schema(self, schema_info: Dict[str, List[Dict[str, Any]]]) -> str:
        """Format schema information as text"""
        schema_text = "Database Schema:\n\n"
        for table_name, columns in schema_info.items():
            schema_text += f"Table: {table_name}\n"
            for col in columns:
                nullable = "NULL" if col["nullable"] else "NOT NULL"
                default = f" DEFAULT {col['default']}" if col["default"] else ""
                schema_text += f"  - {col['column']}: {col['type']} {nullable}{default}\n"
            schema_text += "\n"
        
        return schema_text
    
    async def _generate_answer(self, user_message: str, sql_query: str, query_result: List[Dict[str, Any]]) -> str:
        """Generate natural language answer based on query results"""
        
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

Based on the SQL query results above, provide a clear and helpful answer to the user's question. 
Be conversational and explain what the data shows. If there are no results, explain that.
Answer:
"""
        
        try:
            # Use Groq API for answer generation
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.groq_base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.groq_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "llama-3.1-8b-instant",
                        "messages": [
                            {"role": "system", "content": "You are a helpful database assistant. Provide clear, conversational answers based on query results."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1000
                    }
                )
                
                if response.status_code != 200:
                    raise Exception(f"Groq API error: {response.text}")
                
                result = response.json()
                return result["choices"][0]["message"]["content"].strip()
                
        except Exception as e:
            logger.error(f"Error generating answer: {str(e)}")
            # Fallback to simple response
            if len(query_result) == 0:
                return "No results found for your query."
            else:
                return f"Query executed successfully. Found {len(query_result)} result(s)."
    
    def _clean_sql_query(self, sql_query: str) -> str:
        """Clean up SQL query by removing markdown formatting and extra text"""
        # Remove markdown code blocks
        if sql_query.startswith("```"):
            lines = sql_query.split("\n")
            sql_query = "\n".join(lines[1:-1])  # Remove first and last line (``` markers)
        
        # Remove any remaining backticks or extra formatting
        sql_query = sql_query.replace("`", "").strip()
        
        # Remove any explanatory text before the SQL
        lines = sql_query.split("\n")
        sql_lines = []
        in_sql = False
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if any(keyword in line.upper() for keyword in ["SELECT", "WITH", "INSERT", "UPDATE", "DELETE"]):
                in_sql = True
            if in_sql:
                sql_lines.append(line)
        
        return "\n".join(sql_lines)
