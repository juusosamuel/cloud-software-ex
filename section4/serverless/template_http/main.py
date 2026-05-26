import os
import base64
from google.cloud import storage
import functions_framework
from flask import jsonify


# Add any imports that you may need, but make sure to update requirements.txt

@functions_framework.http
def create_text_file_http(request):
    """HTTP Cloud Function.
    Args:
        request (flask.Request): The request object.
        <https://flask.palletsprojects.com/en/1.1.x/api/#incoming-request-data>
    Returns:
        Return the fileName in the body of the response.
        Return a HTTP status code of 200.
    Note:
        For more information on how Flask integrates with Cloud
        Functions, see the `Writing HTTP functions` page.
        <https://cloud.google.com/functions/docs/writing/http#http_frameworks>
    """
    
    # TODO: Add logic here
    if request.method != 'POST':
        return 'Method not allowed', 405

    request_json = request.get_json(silent=True)

    file_name = request_json.get('fileName')
    file_content_b64 = request_json.get('fileContent')

    if not file_name or not file_content_b64:
        return 'Bad Request', 400

    bucket_name = os.environ.get('BUCKET_ENV_VAR')
    if not bucket_name:
        return 'Internal Server Error', 500

    try:
        file_content = base64.b64decode(file_content_b64)

        # Initialize the Google Cloud Storage client
        storage_client = storage.Client()
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(file_name)

        blob.upload_from_string(file_content)

        # Return the file name in the response
        return jsonify({'fileName': file_name}), 200

    except (ValueError, TypeError) as e:
        return f'Bad Request: Invalid base64 content: {e}', 400
    except Exception as e:
        return f'Internal Server Error: {e}', 500