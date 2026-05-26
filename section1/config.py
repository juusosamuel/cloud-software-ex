from google.cloud import aiplatform
from google.auth import compute_engine
import base64

credentials = compute_engine.Credentials()


aiplatform.init(
    # your Google Cloud Project ID or number
    # environment default used is not set
    project="",

    # the Vertex AI region you will use
    # defaults to us-central1
    location='europe-north1',

    # Google Cloud Storage bucket in same region as location
    # used to stage artifacts
    staging_bucket="",
)

def use_cloud(img_list):
        """
        Perform image classification predictions on an deployed endpoint.
        You are recommended to use the Vertex AI Python SDK for implementation

        Parameters:
        -----------
        img_list : list of str
                A list of absolute file paths to image files that need to be classified.
                Each path points to a flower image in standard formats (JPG, PNG, etc.).

        Returns:
        --------
        list of dict
                A list of dictionaries, one for each input image, where each dictionary
                has the following structure:
                {
                        "prediction": {
                                "class_name_1": probability_1,
                                "class_name_2": probability_2,
                                "class_name_3": probability_3
                        }
                }

                The prediction dictionary contains the top-3 flower class predictions
                with their associated confidence scores (probabilities), sorted by
                descending probability.

        Example:
        --------
        >>> img_list = ["/path/to/flower1.jpg", "/path/to/flower2.jpg"]
        >>> results = use_cloud(img_list)
        >>> print(results)
        [
                {
                        "prediction": {
                                "roses": 0.854352344,
                                "tulips": 0.123454345,
                                "daisies": 0.034535634
                        }
                },
                {
                        "prediction": {
                                "sunflowers": 0.924654578,
                                "roses": 0.064534575,
                                "tulips": 0.023247634
                        }
                }
        ]

        Note: Images are encoded as base64 strings before sending to the endpoint
        """
        endpoint = aiplatform.Endpoint(endpoint_name="3388083508340588544")

        instances = []

        for image_path in img_list:
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode("utf-8")

            instances.append({"data": encoded_string})

        prediction = endpoint.predict(instances=instances)

        results = []

        for prediction in prediction.predictions:
            results.append({"prediction": prediction})

        return results

