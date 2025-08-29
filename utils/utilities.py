from urllib.parse import urlparse

def get_s3_key_from_url(url: str) -> str:
    """
    Extract the S3 object key (path in the bucket) from the S3 URL.
    
    Assumes the URL is of the form:
    https://<bucket-name>.s3.amazonaws.com/<key>
    or
    https://s3.<region>.amazonaws.com/<bucket-name>/<key>
    """
    parsed_url = urlparse(url)
    
    # Remove the leading slash from the path
    path = parsed_url.path.lstrip('/')
    
    # Some URLs have bucket in domain, others in path, handle basic case:
    # If bucket is in domain (like bucket.s3.amazonaws.com), path is the key
    # If bucket is in path (like s3.amazonaws.com/bucket/key), first path segment is bucket
    
    # Extract bucket from hostname if possible
    host_parts = parsed_url.netloc.split('.')
    
    if len(host_parts) >= 4 and host_parts[1] == 's3':
        # URL format: bucket.s3.amazonaws.com/key
        # So path is just key
        return path
    else:
        # URL format: s3.amazonaws.com/bucket/key
        # So first part of path is bucket, rest is key
        path_parts = path.split('/', 1)
        if len(path_parts) == 2:
            return path_parts[1]
        else:
            # no key found
            return ''
        
# Example usage:
url = "https://ai-assessment-accelerator.s3.amazonaws.com/rfp_files/sample_rfp/sample_rfp_41593a5a-e8f8-4d7c-a5da-e4d73bd23fa9_9076f34f-163f-4e67-b590-e925e3d9dbe5.txt"
key = get_s3_key_from_url(url)
print("Extracted key:", key)
