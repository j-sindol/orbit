import math

class FusionUtils:
    @staticmethod
    def pixel_to_angle(pixel_x, img_width, horizontal_fov):
        """픽셀 좌표를 라이다 기준 각도(Radian)로 변환"""
        pixel_offset = pixel_x - (img_width / 2.0)
        # 이미지 좌측(+), 우측(-)
        angle_deg = -(pixel_offset / img_width) * horizontal_fov

        return math.radians(angle_deg)

    @staticmethod
    def extract_clusters(scan_msg, dist_threshold, min_size):
        """LaserScan 데이터를 유클리드 거리 기반으로 클러스터링"""
        points = []
        for i, dist in enumerate(scan_msg.ranges):
            if dist == float('inf') or dist <= 0.1: continue
            angle = scan_msg.angle_min + (i * scan_msg.angle_increment)
            points.append({
                'x': dist * math.cos(angle),
                'y': dist * math.sin(angle),
                'dist': dist,
                'angle': angle
            })

        if not points: return []

        clusters, current_cluster = [], [points[0]]
        for i in range(1, len(points)):
            d = math.sqrt((points[i]['x'] - points[i-1]['x'])**2 + 
                          (points[i]['y'] - points[i-1]['y'])**2)
            if d < dist_threshold:
                current_cluster.append(points[i])
            else:
                if len(current_cluster) >= min_size: clusters.append(current_cluster)
                current_cluster = [points[i]]
        if len(current_cluster) >= min_size: clusters.append(current_cluster)

        processed = []
        for c in clusters:
            avg_x = sum(p['x'] for p in c) / len(c)
            avg_y = sum(p['y'] for p in c) / len(c)
            processed.append({
                'dist': math.sqrt(avg_x**2 + avg_y**2),
                'angle': math.atan2(avg_y, avg_x),
                'x': avg_x, 'y': avg_y
            })
        return processed